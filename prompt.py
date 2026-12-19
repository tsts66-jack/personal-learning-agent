# 把检索到的知识整理成文本
def format_retrieved_items(found_items):
    if not found_items:
        return "（无）"

    lines = []
    for index, item in enumerate(found_items, start=1):
        lines.append(
            f"{index}. 标题：{item['title']}；内容：{item['content']}"
        )
    return "\n".join(lines)


# 构造发给大模型的 Prompt
def build_llm_prompt(question, found_items):
    reference_text = format_retrieved_items(found_items)

    system_prompt = (
        "你是个人学习助手。只能依据下面提供的本地检索资料回答问题。"
        "如果检索资料为空，或者资料不足以回答，必须明确说明没有可靠资料，"
        "不能使用自己的常识补全，不能编造。回答要简洁，并说明依据来自检索资料。"
    )

    user_prompt = (
        f"用户问题：{question}\n\n"
        f"本地检索资料：\n{reference_text}\n\n"
        "请按要求回答。"
    )

    return system_prompt, user_prompt