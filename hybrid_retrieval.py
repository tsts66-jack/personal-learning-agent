from collections import deque
from reranker import rerank_results
from knowledge_graph import get_neighbors
from memory_store import list_memories
from retrieval import bm25_search
from vector_store import vector_search


def hybrid_search(
    query,
    limit=8,
    k=60,
    seed_limit=3,
    max_depth=2,
    max_graph=5
):
    memories = list_memories()
    memory_map = {row[0]: row for row in memories}

    if not memories:
        return [], {}

    # 第一条检索通道：BM25
    bm25_results = bm25_search(query, memories)
    bm25_ids = [row[0] for row, score in bm25_results]

    # 第二条检索通道：向量检索
    vector_results = vector_search(
        query,
        limit=max(limit, seed_limit)
    )
    vector_ids = [
        item["memory_id"]
        for item in vector_results
        if item["memory_id"] in memory_map
    ]

    # 合并两路入口，供图谱扩展使用
    seeds = []
    seed_seen = set()

    for memory_id in bm25_ids[:seed_limit] + vector_ids[:seed_limit]:
        if memory_id not in seed_seen:
            seeds.append(memory_id)
            seed_seen.add(memory_id)

    # 第三条检索通道：知识图谱邻居
    graph_results = []
    visited = set(seeds)
    queue = deque(
        (memory_id, 0, [memory_id])
        for memory_id in seeds
    )

    while queue and len(graph_results) < max_graph:
        current_id, depth, path = queue.popleft()

        if depth >= max_depth:
            continue

        for neighbor in get_neighbors(current_id):
            neighbor_id = neighbor[0]
            relation = neighbor[3]

            if neighbor_id in visited:
                continue

            if neighbor_id not in memory_map:
                continue

            visited.add(neighbor_id)
            next_depth = depth + 1
            next_path = path + [neighbor_id]

            graph_results.append({
                "memory_id": neighbor_id,
                "depth": next_depth,
                "path": next_path,
                "relation": relation
            })

            queue.append(
                (neighbor_id, next_depth, next_path)
            )

            if len(graph_results) >= max_graph:
                break

    # 按 RRF 公式累积各通道的排名分数
    scores = {}
    ranks = {}

    for rank, memory_id in enumerate(bm25_ids, start=1):
        scores[memory_id] = (
            scores.get(memory_id, 0.0)
            + 1 / (k + rank)
        )
        ranks.setdefault(memory_id, {})["bm25"] = rank

    for rank, memory_id in enumerate(vector_ids, start=1):
        scores[memory_id] = (
            scores.get(memory_id, 0.0)
            + 1 / (k + rank)
        )
        ranks.setdefault(memory_id, {})["vector"] = rank

    for rank, item in enumerate(graph_results, start=1):
        memory_id = item["memory_id"]

        scores[memory_id] = (
            scores.get(memory_id, 0.0)
            + 1 / (k + rank)
        )
        ranks.setdefault(memory_id, {})["graph"] = rank

    graph_info = {
        item["memory_id"]: item
        for item in graph_results
    }

    ordered_ids = sorted(
        scores,
        key=lambda memory_id: scores[memory_id],
        reverse=True
    )[:limit]

    results = [
        (memory_map[memory_id], scores[memory_id])
        for memory_id in ordered_ids
    ]

    origins = {}

    for memory_id in ordered_ids:
        origin = {
            "method": "hybrid",
            "bm25_rank": ranks[memory_id].get("bm25"),
            "vector_rank": ranks[memory_id].get("vector"),
            "graph_rank": ranks[memory_id].get("graph")
        }

        if memory_id in graph_info:
            origin.update(graph_info[memory_id])

        origins[memory_id] = origin

    results = rerank_results(
        query,
        results,
        origins,
        limit=limit
    )

    return results, origins