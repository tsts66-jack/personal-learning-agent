# 本地知识库：加 keywords，用来做关键词命中
KNOWLEDGE_BASE = [
    {
        "id": "k001",
        "title": "RAG",
        "content": "RAG 是检索增强生成，先查资料再让大模型回答。",
        "keywords": ["RAG", "检索增强", "检索增强生成", "先查资料"]
    },
    {
        "id": "k002",
        "title": "向量数据库",
        "content": "向量数据库用来存储文本转成的向量，做语义相似检索。",
        "keywords": ["向量", "向量数据库", "语义检索", "embedding"]
    },
    {
        "id": "k003",
        "title": "MySQL 行锁",
        "content": "行锁只锁住当前操作的行，用来减少并发冲突。",
        "keywords": ["行锁", "MySQL", "并发", "锁", "超卖"]
    }
]


# 朴素打分：命中几个关键词就记几分
def search_knowledge(question):
    scored = []

    for item in KNOWLEDGE_BASE:
        score = 0

        # 标题直接出现，权重高一点
        if item["title"] in question:
            score += 2

        # 命中关键词，每个加 1 分
        for word in item["keywords"]:
            if word in question:
                score += 1

        # 只有分数 > 0 才算检索到
        if score > 0:
            scored.append((score, item))

    # 分数高的排前面
    scored.sort(key=lambda x: x[0], reverse=True)

    # 只返回知识条目，保持原来的返回格式
    results = [item for score, item in scored]
    return results