from __future__ import annotations

import pytest

from memory_store import MemoryStore
from models import MemoryInput
from retrieval import HybridRetriever


TOPICS = [
    ("RAG", "检索增强生成先找到本地证据再组织回答"),
    ("向量数据库", "embedding 向量相似度用于语义召回"),
    ("BM25", "词频和逆文档频率计算文档相关性"),
    ("RRF", "倒数排名融合多个检索列表"),
    ("LangGraph", "StateGraph 用节点和边编排 Agent 流程"),
    ("ChromaDB", "PersistentClient 本地持久化向量集合"),
    ("SQLite", "事务数据库保存结构化长期记忆"),
    ("Redis", "短时缓存检索结果并设置过期时间"),
    ("Pydantic", "BaseModel 验证输入字段和数据约束"),
    ("知识图谱", "节点边和关系邻居支持关联扩展"),
    ("CrossEncoder", "交叉编码器对查询文档对进行重排"),
    ("Agent Runtime", "运行时限制检索次数深度和输出预算"),
    ("意图分类", "识别采集查询复盘更新并分派流程"),
    ("上下文工程", "上下文经过策略编译范围限制和组装"),
    ("Scope Restriction", "白名单限制可检索的记忆类型"),
    ("证据校验", "回答引用必须对应检索到的记忆来源"),
    ("长期记忆", "保存知识点问题勘误拓展和版本"),
    ("Correction", "勘误检查冲突并保留认知修订历史"),
    ("Extension", "拓展记忆连接相关概念和新理解"),
    ("Question", "证据不足的问题进入待学习队列"),
    ("Trace", "事件链记录检索推理校验和同步阶段"),
    ("Token Budget", "上下文预算控制证据文本长度"),
    ("Fallback", "服务失效时退回本地规则回答"),
    ("Hybrid RAG", "BM25 向量检索图扩展和 RRF 融合"),
    ("多跳检索", "图邻域遍历按深度上限扩展知识"),
    ("Knowledge Tracing", "提问证据修订反映知识掌握变化"),
]

TEMPLATES = [
    "请解释 {topic} 的核心作用。",
    "{topic} 在这个系统中如何工作？",
    "我想复习一下 {topic}。",
    "这个项目里的 {topic} 负责什么？",
    "简要说明 {topic}。",
    "{topic} 的用途是什么？",
    "能根据笔记介绍 {topic} 吗？",
    "查找关于 {topic} 的知识。",
    "我忘了 {topic} 的定义，请回顾。",
    "和 {topic} 相关的记录有哪些？",
]

CASES = [(topic, content, template.format(topic=topic))
         for topic, content in TOPICS for template in TEMPLATES]
assert len(CASES) == 260


@pytest.fixture(scope="module")
def evaluation_retriever(tmp_path_factory):
    store = MemoryStore(tmp_path_factory.mktemp("retrieval-eval") / "eval.db")
    for topic, content in TOPICS:
        store.add_memory(MemoryInput(title=topic, content=content, source_text=f"学习材料：{topic}。{content}"), "seed")
    return HybridRetriever(store)


@pytest.mark.parametrize("topic,content,query", CASES)
def test_knowledge_retrieval_evaluation_260_cases(evaluation_retriever, topic, content, query):
    results = evaluation_retriever.search(query, top_k=3, max_tokens=600)
    assert results, f"no evidence for {query!r}"
    assert any(item.title == topic for item in results), f"missed {topic!r} for {query!r}"
