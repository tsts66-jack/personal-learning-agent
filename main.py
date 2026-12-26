from query_cache import invalidate_query_cache
from vector_store import sync_memories_to_chroma, vector_search
from agent_runtime import run_agent
from pydantic import ValidationError
from graph_retrieval import graph_search
from knowledge_graph import (
    init_graph_db,
    add_relation,
    get_neighbors
)
from conflict_check import find_potential_conflicts
import sqlite3
from version_store import (
    init_version_db,
    revise_memory,
    get_versions
)
from trace_store import init_trace_db, save_trace, get_trace
from memory_store import init_db, save_memory, list_memories
from retrieval import bm25_search
from models import Memory, MemoryKind


def capture_memory():
    print("\n===== 选择记忆类型 =====")
    print("1. 概念 Concept")
    print("2. 疑问 Question")
    print("3. 勘误 Correction")
    print("4. 扩展 Extension")

    kinds = {
        "1": MemoryKind.CONCEPT,
        "2": MemoryKind.QUESTION,
        "3": MemoryKind.CORRECTION,
        "4": MemoryKind.EXTENSION
    }

    choice = input("请选择类型：").strip()
    kind = kinds.get(choice)

    if kind is None:
        print("类型选择错误")
        return

    title = input("请输入知识点名称：").strip()
    content = input("请输入学习内容：").strip()
    source = input("请输入笔记来源：").strip()

    if not title or not content or not source:
        print("输入不能为空")
        return

    try:
        memory = Memory(
            title=title,
            content=content,
            source=source,
            kind=kind
        )
    except ValidationError as exc:
        print(f"记忆校验失败：{exc}")
        return

    conflicts = find_potential_conflicts(memory)

    if conflicts:
        print("\n发现可能冲突的已有记忆")

        for row in conflicts:
            memory_id, old_title, old_content, old_source, old_kind = row

            print(f"\n记忆编号：{memory_id}")
            print(f"标题：{old_title}")
            print(f"已有内容：{old_content}")
            print(f"来源：{old_source}")


        choice = input(
            "仍要新增这条记忆吗？输入 y 确认："
        ).strip().lower()

        if choice != "y":
            print("已取消新增，可通过菜单 4 修订已有记忆")
            return
    if save_memory(memory):
        invalidate_query_cache()
        print(f"记忆保存成功，类型为 {kind.value}")
    else:
        print("该记忆已经存在")

def query_memory():
    keyword = input("请输入查询关键词：").strip()

    if not keyword:
        print("关键词不能为空")
        return

    try:
        state = run_agent(keyword)
        print(f"识别意图：{state.get('intent')}")
        print(f"分类方式：{state.get('intent_source')}")
        print("\n===== 草稿回答 =====")
        print(state.get("answer", ""))

        check = state.get("citation_check", {})
        print("\n===== 引用校验 =====")
        print(check.get("message", "没有校验结果"))
        print(f"校验通过：{check.get('valid', False)}")
        print(f"\n识别意图：{state.get('intent')}")
        print(f"使用的证据编号：{state.get('used_ids', [])}")
        print(f"上下文字符数：{state.get('context_chars', 0)}")

        print("\n===== Agent 上下文 =====")
        print(state.get("context", "") or "暂无可用上下文")
        print(f"识别意图：{state.get('intent')}")
    except ValidationError as exc:
        print(f"查询输入校验失败：{exc}")
        return

    results = state.get("results", [])
    origins = state.get("origins", {})

    print(state.get("message", ""))

    if not state.get("verified", False) and results:
        print("证据检查未通过")
        return

    # 保存本次查询的溯源记录
    trace_id = save_trace(keyword, results)
    print(f"溯源编号：{trace_id}")

    if not results:
        print("没有找到相关记忆")
        print(f"溯源编号：{trace_id}")
        return

    print("\n===== 查询结果 =====")

    for memory, score in results:
        memory_id, title, content, source, kind = memory
        print(f"\n记忆编号：{memory_id}")
        origin = origins[memory_id]

        if origin["method"] == "hybrid":
            print("\n召回方式：BM25 + 向量 + 图谱 + RRF")
            print(f"BM25 排名：{origin['bm25_rank']}")
            print(f"向量排名：{origin['vector_rank']}")
            print(f"图谱排名：{origin['graph_rank']}")
            print(f"RRF 分数：{origin['rrf_score']:.3f}")
            print(f"Cross-encoder 分数：{origin.get('cross_encoder_score')}")
            if origin.get("path"):
                print(f"图谱路径：{origin['path']}")
                print(f"图谱深度：{origin['depth']}")
                print(f"关系类型：{origin['relation']}")

        elif origin["method"] == "bm25":
            print("\n召回方式：BM25")

        else:
            print("\n召回方式：图谱扩展")
            print(f"检索深度：{origin['depth']}")
            print(f"召回路径：{origin['path']}")
            print(f"最后一条关系：{origin['relation']}")

def show_trace():
    trace_id = input("请输入溯源编号：").strip()

    if not trace_id:
        print("溯源编号不能为空")
        return

    trace = get_trace(trace_id)

    if trace is None:
        print("没有找到该溯源记录")
        return

    print("\n===== 溯源详情 =====")
    print(f"溯源编号：{trace['trace_id']}")
    print(f"查询内容：{trace['query']}")
    print(f"查询时间：{trace['created_at']}")

    evidence = trace["evidence"]

    if not evidence:
        print("本次查询没有命中知识")
        return

    for index, item in enumerate(evidence, start=1):
        print(f"\n证据 {index}")
        print(f"记忆编号：{item['memory_id']}")
        print(f"标题：{item['title']}")
        print(f"内容：{item['content']}")
        print(f"来源：{item['source']}")
        print(f"类型：{item['kind']}")
        print(f"相关性分数：{item['score']:.3f}")

def update_memory():
    value = input("请输入记忆编号：").strip()

    if not value.isdigit():
        print("请输入有效的数字编号")
        return

    memory_id = int(value)
    content = input("请输入新的学习内容：").strip()
    source = input("请输入新的证据来源：").strip()
    reason = input("请输入修订原因：").strip()

    try:
        version = revise_memory(
            memory_id,
            content,
            source,
            reason
        )
        invalidate_query_cache()
        print(f"修订成功，当前版本为 v{version}")

    except (ValueError, sqlite3.IntegrityError) as exc:
        print(f"修订失败：{exc}")

def show_versions():
    value = input("请输入记忆编号：").strip()

    if not value.isdigit():
        print("请输入有效的数字编号")
        return

    versions = get_versions(int(value))

    if not versions:
        print("暂无修订历史")
        return

    print("\n===== 知识版本历史 =====")

    for version, content, source, reason, created_at in versions:
        print(f"\n版本：v{version}")
        print(f"内容：{content}")
        print(f"来源：{source}")
        print(f"修订原因：{reason}")
        print(f"记录时间：{created_at}")

def link_memories():
    try:
        from_id = int(input("请输入起点记忆编号：").strip())
        to_id = int(input("请输入终点记忆编号：").strip())

        print("1. 相关 related")
        print("2. 扩展 extends")
        print("3. 纠正 corrects")

        choice = input("请选择关系类型：").strip()

        relations = {
            "1": "related",
            "2": "extends",
            "3": "corrects"
        }

        relation = relations.get(choice)

        if relation is None:
            print("关系类型选择错误")
            return

        if add_relation(from_id, to_id, relation):
            invalidate_query_cache()
            print("知识关系创建成功")
        else:
            print("该关系已经存在")

    except ValueError as exc:
        print(f"创建失败：{exc}")

def show_neighbors():
    try:
        memory_id = int(input("请输入记忆编号：").strip())
    except ValueError:
        print("请输入有效的数字编号")
        return

    neighbors = get_neighbors(memory_id)

    if not neighbors:
        print("没有找到关联知识")
        return

    print("\n===== 关联知识 =====")

    for mid, title, content, relation, start, end in neighbors:
        print(f"\n记忆编号：{mid}")
        print(f"标题：{title}")
        print(f"内容：{content}")
        print(f"关系：{start} --{relation}--> {end}")
def main():
    init_db()
    init_trace_db()
    init_version_db()
    init_graph_db()

    while True:
        print("\n===== Personal Learning Agent =====")
        print("1. 保存学习笔记")
        print("2. 查询学习记忆")
        print("3. 查看溯源记录")
        print("4. 修订知识记忆")
        print("5. 查看版本历史")
        print("6. 建立知识关系")
        print("7. 查看关联知识")
        print("8. 同步记忆到向量库")
        print("9. 向量检索")
        print("0. 退出程序")

        choice = input("请选择功能：").strip()

        if choice == "1":
            capture_memory()
        elif choice == "2":
            query_memory()
        elif choice == "3":
            show_trace()
        elif choice == "4":
            update_memory()
        elif choice == "5":
            show_versions()
        elif choice == "6":
            link_memories()
        elif choice == "7":
            show_neighbors()
        elif choice == "0":
            print("Agent 已退出")
            break
        elif choice == "8":
            count = sync_memories_to_chroma()
            invalidate_query_cache()
            print(f"已同步 {count} 条记忆")

        elif choice == "9":
            query = input("请输入语义查询：").strip()

            if not query:
                print("查询不能为空")
            else:
                for match in vector_search(query):
                    print(f"\n记忆编号：{match['memory_id']}")
                    print(f"内容：{match['document']}")
                    print(f"来源：{match['metadata']['source']}")
                    print(f"距离：{match['distance']:.4f}")
        else:
            print("输入错误，请重新选择")



if __name__ == "__main__":
    main()