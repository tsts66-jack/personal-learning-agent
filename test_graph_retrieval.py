import pytest
import graph_retrieval


@pytest.fixture
def mock_graph(monkeypatch):
    memories = [
        (1, "Redis", "缓存", "笔记", "concept"),
        (2, "Redis 过期机制", "处理过期键", "笔记", "concept"),
        (3, "缓存穿透", "查询不存在的数据", "笔记", "concept")
    ]

    monkeypatch.setattr(
        graph_retrieval,
        "list_memories",
        lambda: memories
    )

    # 固定 BM25 入口，便于验证图谱遍历
    monkeypatch.setattr(
        graph_retrieval,
        "bm25_search",
        lambda query, rows: [(rows[0], 8.0)]
    )

    # 1 → 2 → 3，同时加入指回 1 的关系
    neighbors = {
        1: [(2, "Redis 过期机制", "处理过期键", "extends", 1, 2)],
        2: [(3, "缓存穿透", "查询不存在的数据", "related", 2, 3)],
        3: [(1, "Redis", "缓存", "related", 3, 1)]
    }

    monkeypatch.setattr(
        graph_retrieval,
        "get_neighbors",
        lambda memory_id: neighbors.get(memory_id, [])
    )


@pytest.mark.parametrize(
    "depth, expected_ids",
    [
        (0, {1}),
        (1, {1, 2}),
        (2, {1, 2, 3})
    ]
)
def test_graph_depth(mock_graph, depth, expected_ids):
    results, origins = graph_retrieval.graph_search(
        "Redis",
        seed_limit=1,
        max_depth=depth
    )

    actual_ids = {row[0] for row, score in results}

    assert actual_ids == expected_ids


def test_multi_hop_path(mock_graph):
    results, origins = graph_retrieval.graph_search(
        "Redis",
        seed_limit=1,
        max_depth=3
    )

    assert origins[3]["path"] == [1, 2, 3]
    assert origins[3]["depth"] == 2

    # 有循环关系时也不能重复加入节点
    ids = [row[0] for row, score in results]
    assert len(ids) == len(set(ids))


def test_neighbor_limit(mock_graph):
    results, origins = graph_retrieval.graph_search(
        "Redis",
        seed_limit=1,
        max_depth=2,
        max_neighbors=1
    )

    assert len(results) == 2
    assert 2 in origins
    assert 3 not in origins


@pytest.mark.parametrize(
    "options",
    [
        {"seed_limit": 0},
        {"max_depth": -1},
        {"max_neighbors": -1}
    ]
)
def test_invalid_parameters(options):
    with pytest.raises(ValueError):
        graph_retrieval.graph_search("Redis", **options)