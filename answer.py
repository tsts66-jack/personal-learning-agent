from config import ANSWER_MODE
from prompt import build_llm_prompt
from llm_client import mock_chat


def build_local_answer(question, found_items):
    if not found_items:
        return "本地知识库里没有相关内容，暂时不能给出可靠回答。"

    parts = []
    for item in found_items:
        parts.append(item["content"])

    return "根据本地资料：" + " ".join(parts)


def build_llm_answer(question, found_items):
    system_prompt, user_prompt = build_llm_prompt(question, found_items)

    # 现在走 Mock，不调用真实接口
    return mock_chat(system_prompt, user_prompt)


def build_answer(question, found_items):
    if ANSWER_MODE == "llm":
        return build_llm_answer(question, found_items)

    return build_local_answer(question, found_items)