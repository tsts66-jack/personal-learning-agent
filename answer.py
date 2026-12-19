from config import ANSWER_MODE
from prompt import build_llm_prompt


def build_local_answer(question, found_items):
    if not found_items:
        return "本地知识库里没有相关内容，暂时不能给出可靠回答。"

    parts = []
    for item in found_items:
        parts.append(item["content"])

    return "根据本地资料：" + " ".join(parts)


def build_llm_answer(question, found_items):
    system_prompt, user_prompt = build_llm_prompt(question, found_items)

    # 当前阶段只检查 Prompt，不真正调用模型
    return (
        "LLM 模式已启用，但尚未调用接口。\n"
        "System Prompt：\n"
        f"{system_prompt}\n\n"
        "User Prompt：\n"
        f"{user_prompt}"
    )


def build_answer(question, found_items):
    if ANSWER_MODE == "llm":
        return build_llm_answer(question, found_items)

    return build_local_answer(question, found_items)