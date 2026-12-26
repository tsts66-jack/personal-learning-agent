def build_hit_answer(name, ask_count, status, evidence_id=None):
    citation = f"\n证据记忆：[{evidence_id}]" if evidence_id else ""
    return f"本地记忆：{name}\n查询次数：{ask_count}，学习状态：{status}。{citation}"


def build_no_evidence_answer():
    return (
        "本地知识库暂无可靠资料，已加入待学习清单。\n"
        "不会硬编答案，后续补充资料后再回答。"
    )
