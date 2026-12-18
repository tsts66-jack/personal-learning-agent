# 根据检索结果生成回答，暂时不用大模型
def build_answer(question, found_items):
    if not found_items:
        return "本地知识库里没有相关内容，暂时不能给出可靠回答。"

    # 把命中的知识内容拼接起来
    parts = []
    for item in found_items:
        parts.append(item["content"])

    return "根据本地资料：" + " ".join(parts)