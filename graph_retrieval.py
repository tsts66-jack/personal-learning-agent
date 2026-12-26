from collections import deque

from knowledge_graph import get_neighbors
from memory_store import list_memories
from retrieval import bm25_search


def graph_search(
    query,
    seed_limit=3,
    max_depth=2,
    max_neighbors=5
):
    if seed_limit < 1 or max_depth < 0 or max_neighbors < 0:
        raise ValueError("检索参数无效")

    memories = list_memories()
    memory_map = {row[0]: row for row in memories}

    seeds = bm25_search(query, memories)[:seed_limit]

    results = list(seeds)
    origins = {}
    visited = set()
    queue = deque()

    # 将 BM25 命中的知识加入队列
    for row, score in seeds:
        memory_id = row[0]

        visited.add(memory_id)

        origins[memory_id] = {
            "method": "bm25",
            "depth": 0,
            "path": [memory_id]
        }

        queue.append((memory_id, score, 0))

    added = 0

    # 广度优先遍历知识图谱
    while queue and added < max_neighbors:
        current_id, current_score, depth = queue.popleft()

        if depth >= max_depth:
            continue

        for neighbor in get_neighbors(current_id):
            neighbor_id = neighbor[0]
            relation = neighbor[3]

            if neighbor_id in visited:
                continue

            if neighbor_id not in memory_map:
                continue

            next_depth = depth + 1
            next_score = current_score * 0.5

            visited.add(neighbor_id)

            results.append((
                memory_map[neighbor_id],
                next_score
            ))

            origins[neighbor_id] = {
                "method": "graph",
                "from_id": current_id,
                "relation": relation,
                "depth": next_depth,
                "path": origins[current_id]["path"] + [neighbor_id]
            }

            queue.append((
                neighbor_id,
                next_score,
                next_depth
            ))

            added += 1

            if added >= max_neighbors:
                break

    results.sort(
        key=lambda item: item[1],
        reverse=True
    )

    return results, origins