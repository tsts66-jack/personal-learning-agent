import pytest
import hybrid_retrieval


def test_rrf_fusion(monkeypatch):
    memories = [
        (1, "Redis", "缓存", "笔记", "concept"),
        (2, "缓存机制", "Redis 缓存", "笔记", "concept"),
        (3, "数据存储", "向量检索", "笔记", "concept")
    ]

    monkeypatch.setattr(
        hybrid_retrieval,
        "list_memories",
        lambda: memories
    )

    monkeypatch.setattr(
        hybrid_retrieval,
        "bm25_search",
        lambda query, rows: [
            (rows[0], 5.0),
            (rows[1], 3.0)
        ]
    )

    monkeypatch.setattr(
        hybrid_retrieval,
        "vector_search",
        lambda query, limit: [
            {"memory_id": 2},
            {"memory_id": 3}
        ]
    )

    # 本测试只检查 RRF，跳过重排
    monkeypatch.setattr(
        hybrid_retrieval,
        "rerank_results",
        lambda query, results, origins, limit: results
    )

    results, origins = hybrid_retrieval.hybrid_search(
        "Redis",
        limit=3,
        k=60,
        max_depth=0
    )

    # 两路都召回的记忆应排在第一
    assert results[0][0][0] == 2

    expected = 1 / 62 + 1 / 61
    assert results[0][1] == pytest.approx(expected)

    assert origins[2]["bm25_rank"] == 2
    assert origins[2]["vector_rank"] == 1
    assert origins[2]["graph_rank"] is None