from config import ANSWER_MODE


# 原来的模板回答逻辑
def build_local_answer(question, found_items):
    if not found_items:
        return "本地知识库里没有相关内容，暂时不能给出可靠回答。"

    parts = []
    for item in found_items:
        parts.append(item["content"])

    return "根据本地资料：" + " ".join(parts)


# LLM 占位：这一步不真正调用接口
def build_llm_answer(question, found_items):
    fallback = build_local_answer(question, found_items)
    return "LLM 模式还未接入，当前先回退到本地回答。\n" + fallback


# 统一入口，demo.py 只调用这个
def build_answer(question, found_items):
    if ANSWER_MODE == "llm":
        return build_llm_answer(question, found_items)

    return build_local_answer(question, found_items)