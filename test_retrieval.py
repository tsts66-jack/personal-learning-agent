from retrieval import bm25_search


def test_bm25_search():
    memories = [
        (1, "Redis", "Redis 可以缓存热点数据", "笔记", "concept"),
        (2, "RAG", "RAG 先检索证据再生成答案", "笔记", "concept"),
        (3, "MySQL", "MySQL 使用索引提高查询效率", "笔记", "concept"),
    ]

    results = bm25_search("Redis 缓存", memories)

    for memory, score in results:
        print(memory[1], round(score, 3))

    assert len(results) > 0
    assert results[0][0][1] == "Redis"


if __name__ == "__main__":
    test_bm25_search()