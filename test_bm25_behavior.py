import pytest

from retrieval import bm25_search


@pytest.fixture
def memories():
    return [
        (1, "Redis", "Redis 可以缓存热点数据", "笔记", "concept"),
        (2, "MySQL", "MySQL 使用索引提高查询效率", "笔记", "concept"),
        (3, "RAG", "RAG 先检索证据再生成答案", "笔记", "concept")
    ]


@pytest.mark.parametrize(
    "query, expected_id",
    [
        ("Redis", 1),
        ("MySQL", 2),
        ("RAG", 3)
    ]
)
def test_relevant_memory_first(memories, query, expected_id):
    results = bm25_search(query, memories)

    assert results
    assert results[0][0][0] == expected_id


def test_scores_sorted(memories):
    results = bm25_search("Redis", memories)
    scores = [score for _, score in results]

    assert scores == sorted(scores, reverse=True)