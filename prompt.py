def _value(item, key, default=""):
    return getattr(item, key, item.get(key, default) if isinstance(item, dict) else default)


def format_retrieved_items(found_items, max_chars=16_000):
    if not found_items:
        return "（无）"

    lines = []
    remaining = max_chars
    for item in found_items:
        line = (f"[{_value(item, 'id')}] 标题：{_value(item, 'title')}；"
                f"内容：{_value(item, 'content')}；原文证据：{_value(item, 'source_text')}")
        if len(line) > remaining:
            if not lines:
                lines.append(line[:remaining])
            break
        lines.append(line)
        remaining -= len(line) + 1
    return "\n".join(lines)


# 构造发给大模型的 Prompt
def build_llm_prompt(question, found_items):
    reference_text = format_retrieved_items(found_items)

    system_prompt = ("你是个人学习助手，只能依据给定的本地证据回答。"
                     "每个事实句都要引用对应记忆 ID，格式为 [ID]。"
                     "证据不足时明确拒答，不使用外部常识补全。")

    user_prompt = (
        f"用户问题：{question}\n\n"
        f"本地检索资料：\n{reference_text}\n\n"
        "请按要求回答。"
    )

    return system_prompt, user_prompt
