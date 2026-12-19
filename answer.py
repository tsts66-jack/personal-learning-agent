def build_hit_answer(name, ask_count, status):
    return (
        f"命中本地知识点：{name}\n"
        f"当前累计提问：{ask_count}，状态：{status}。\n"
        f"说明：当前是规则模板回答，还没有接入 LLM 和向量检索。"
    )


def build_no_evidence_answer():
    return (
        "本地知识库暂无可靠资料，已加入待学习清单。\n"
        "不会硬编答案，后续补充资料后再回答。"
    )