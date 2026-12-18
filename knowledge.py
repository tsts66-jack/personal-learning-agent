# 最小本地知识库，先手写几条
KNOWLEDGE_BASE = [
    {
        "id": "k001",
        "title": "RAG",
        "content": "RAG 是检索增强生成，先查资料再让大模型回答。"
    },
    {
        "id": "k002",
        "title": "向量数据库",
        "content": "向量数据库用来存储文本转成的向量，做语义相似检索。"
    },
    {
        "id": "k003",
        "title": "MySQL 行锁",
        "content": "行锁只锁住当前操作的行，用来减少并发冲突。"
    }
]

# 朴素关键词匹配：问题里包含标题就算命中
def search_knowledge(question):
    results = []

    for item in KNOWLEDGE_BASE:
        if item["title"] in question:
            results.append(item)

    return results