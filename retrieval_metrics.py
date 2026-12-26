def recall_at_k(ranked_ids, relevant_ids, k):
    if k < 1:
        raise ValueError("k 必须大于 0")

    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("相关证据集合不能为空")

    retrieved = set(ranked_ids[:k])
    return len(retrieved & relevant) / len(relevant)


def mrr_at_k(ranked_ids, relevant_ids, k):
    if k < 1:
        raise ValueError("k 必须大于 0")

    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("相关证据集合不能为空")

    for rank, memory_id in enumerate(ranked_ids[:k], start=1):
        if memory_id in relevant:
            return 1 / rank

    return 0.0