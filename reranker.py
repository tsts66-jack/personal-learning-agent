from sentence_transformers import CrossEncoder


MODEL_NAME = "BAAI/bge-reranker-v2-m3"
_model = None


def get_reranker():
    global _model

    if _model is None:
        _model = CrossEncoder(
            MODEL_NAME,
            device="cpu",
            max_length=512
        )

    return _model


def rerank_results(query, results, origins, limit=8):
    if not results:
        return results

    model = get_reranker()

    pairs = [
        (
            query,
            f"{memory[1]}\n{memory[2]}"
        )
        for memory, rrf_score in results
    ]

    scores = model.predict(
        pairs,
        batch_size=8,
        show_progress_bar=False
    )

    reranked = []

    for (memory, rrf_score), cross_score in zip(results, scores):
        memory_id = memory[0]
        cross_score = float(cross_score)

        origins[memory_id]["rrf_score"] = float(rrf_score)
        origins[memory_id]["cross_encoder_score"] = cross_score

        reranked.append((memory, cross_score))

    reranked.sort(
        key=lambda item: item[1],
        reverse=True
    )

    return reranked[:limit]