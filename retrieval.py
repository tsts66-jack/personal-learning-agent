from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter, defaultdict, deque
from typing import Protocol

from models import MemoryKind, MemoryRecord, RetrievedMemory
from memory_store import MemoryStore


def tokenize(text: str) -> list[str]:
    """Small dependency-free tokenizer with word tokens and CJK bigrams."""
    tokens: list[str] = []
    for chunk in re.findall(r"[a-zA-Z0-9_+#.-]+|[\u3400-\u9fff]+", text.lower()):
        if re.fullmatch(r"[\u3400-\u9fff]+", chunk):
            tokens.extend(chunk[i:i + 2] for i in range(max(1, len(chunk) - 1)))
            if len(chunk) == 1:
                tokens.append(chunk)
        else:
            tokens.append(chunk)
    return tokens


class VectorIndex(Protocol):
    def upsert(self, memory: MemoryRecord) -> None: ...
    def search(self, query: str, limit: int) -> list[tuple[str, float]]: ...


class ChromaVectorIndex:
    """Optional local Chroma adapter; SQLite remains the source of truth."""

    def __init__(self, path: str | None = None) -> None:
        import chromadb  # type: ignore[import-not-found]

        client = chromadb.PersistentClient(path=path or os.getenv("CHROMA_PATH", "./.chroma"))
        self.collection = client.get_or_create_collection("learning_memories")

    def upsert(self, memory: MemoryRecord) -> None:
        self.collection.upsert(
            ids=[memory.id],
            documents=[f"{memory.title}\n{memory.content}\n{memory.source_text}"],
            metadatas=[{"kind": memory.kind.value, "revision": memory.revision}],
        )

    def search(self, query: str, limit: int) -> list[tuple[str, float]]:
        result = self.collection.query(query_texts=[query], n_results=limit)
        ids = (result.get("ids") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        return [(memory_id, 1.0 / (1.0 + max(float(distance), 0.0)))
                for memory_id, distance in zip(ids, distances)]


class RetrievalCache:
    """Optional Redis response cache. Cache failures are transparent to callers."""

    def __init__(self, url: str | None = None) -> None:
        self.client = None
        target = url or os.getenv("REDIS_URL", "")
        if target:
            try:
                import redis  # type: ignore[import-not-found]

                self.client = redis.Redis.from_url(target, decode_responses=True, socket_connect_timeout=0.3)
                self.client.ping()
            except Exception:
                self.client = None

    def get(self, key: str) -> list[dict] | None:
        try:
            value = self.client.get(key) if self.client else None
            return json.loads(value) if value else None
        except Exception:
            return None

    def set(self, key: str, value: list[dict]) -> None:
        try:
            if self.client:
                self.client.setex(key, 60, json.dumps(value, ensure_ascii=False))
        except Exception:
            pass


class HybridRetriever:
    def __init__(self, store: MemoryStore, vector_index: VectorIndex | None = None,
                 cache: RetrievalCache | None = None) -> None:
        self.store = store
        self.vector_index = vector_index
        self.cache = cache or RetrievalCache()
        self.cross_encoder = None
        if os.getenv("RERANKER_ENABLED", "0").lower() in {"1", "true", "yes"}:
            try:
                from sentence_transformers import CrossEncoder  # type: ignore[import-not-found]

                model_name = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
                self.cross_encoder = CrossEncoder(model_name)
            except Exception:
                self.cross_encoder = None

    def index(self, memory: MemoryRecord) -> None:
        if self.vector_index:
            try:
                self.vector_index.upsert(memory)
            except Exception:
                pass

    def search(self, query: str, *, scope: list[MemoryKind] | None = None,
               top_k: int = 6, graph_depth: int = 2, max_tokens: int = 1200) -> list[RetrievedMemory]:
        memories = [m for m in self.store.list_memories() if scope is None or m.kind in scope]
        scope_values = sorted(kind.value for kind in scope) if scope else ["*"]
        version = hashlib.sha256("|".join(f"{m.id}:{m.revision}" for m in memories).encode()).hexdigest()[:12]
        cache_payload = f"{query.strip().lower()}|{scope_values}|{top_k}|{graph_depth}|{max_tokens}|{version}"
        cache_key = "learning:retrieval:" + hashlib.sha256(cache_payload.encode()).hexdigest()
        cached = self.cache.get(cache_key)
        if cached is not None:
            try:
                return [RetrievedMemory.model_validate(item) for item in cached]
            except Exception:
                pass

        if not memories:
            return []

        graph_depth = max(0, min(graph_depth, 3))
        top_k = max(1, min(top_k, 20))

        lexical = self._bm25(query, memories)
        by_id = {item.id: item for item in memories}
        vector: dict[str, float] = {}
        if self.vector_index:
            try:
                vector = {memory_id: score for memory_id, score in self.vector_index.search(query, max(top_k * 3, 12))
                          if memory_id in by_id}
            except Exception:
                vector = {}

        rank_scores: dict[str, float] = defaultdict(float)
        sources: dict[str, set[str]] = defaultdict(set)
        for source, ranked in (("bm25", lexical), ("vector", sorted(vector, key=vector.get, reverse=True))):
            for rank, memory_id in enumerate(ranked, start=1):
                rank_scores[memory_id] += 1.0 / (60 + rank)
                sources[memory_id].add(source)

        base_ids = sorted(rank_scores, key=rank_scores.get, reverse=True)[:max(top_k * 2, 8)]
        graph_hops: dict[str, int] = {}
        queue = deque((memory_id, 0) for memory_id in base_ids[:top_k])
        seen = set(base_ids[:top_k])
        while queue:
            current, depth = queue.popleft()
            if depth >= graph_depth:
                continue
            for neighbor in self.store.neighbors(current):
                if neighbor in seen or neighbor not in by_id:
                    continue
                seen.add(neighbor)
                graph_hops[neighbor] = depth + 1
                rank_scores[neighbor] += 1.0 / (60 + len(graph_hops))
                sources[neighbor].add("graph")
                queue.append((neighbor, depth + 1))

        query_tokens = set(tokenize(query))
        ranked_ids = sorted(
            rank_scores,
            key=lambda memory_id: rank_scores[memory_id] + self._rerank_overlap(query_tokens, by_id[memory_id]),
            reverse=True,
        )
        if self.cross_encoder:
            try:
                pairs = [(query, f"{by_id[memory_id].title}\n{by_id[memory_id].content}\n{by_id[memory_id].source_text}")
                         for memory_id in ranked_ids[:max(top_k * 3, 12)]]
                scores = self.cross_encoder.predict(pairs)
                reranked = sorted(zip(ranked_ids, scores), key=lambda item: float(item[1]), reverse=True)
                ranked_ids = [memory_id for memory_id, _ in reranked] + ranked_ids[len(reranked):]
            except Exception:
                pass

        output: list[RetrievedMemory] = []
        budget = max_tokens
        for memory_id in ranked_ids:
            memory = by_id[memory_id]
            cost = max(1, (len(memory.title) + len(memory.content) + len(memory.source_text)) // 4)
            if cost > budget:
                continue
            budget -= cost
            output.append(RetrievedMemory(
                id=memory.id, kind=memory.kind, title=memory.title, content=memory.content,
                source_text=memory.source_text, tags=memory.tags, revision=memory.revision,
                score=rank_scores[memory_id], retrieval_sources=sorted(sources[memory_id]),
                hop=graph_hops.get(memory_id, 0),
            ))
            if len(output) >= top_k:
                break
        self.cache.set(cache_key, [item.model_dump(mode="json") for item in output])
        return output

    @staticmethod
    def _bm25(query: str, memories: list[MemoryRecord], k1: float = 1.5, b: float = 0.75) -> list[str]:
        query_terms = set(tokenize(query))
        documents = [tokenize(f"{m.title} {m.content} {' '.join(m.tags)}") for m in memories]
        n = len(documents)
        average_length = sum(map(len, documents)) / max(n, 1)
        df = Counter(term for document in documents for term in set(document))
        scored: list[tuple[float, str]] = []
        for memory, document in zip(memories, documents):
            frequencies = Counter(document)
            score = 0.0
            for term in query_terms:
                if frequencies[term] == 0:
                    continue
                idf = max(0.0, __import__("math").log(1 + (n - df[term] + 0.5) / (df[term] + 0.5)))
                denom = frequencies[term] + k1 * (1 - b + b * len(document) / max(average_length, 1))
                score += idf * frequencies[term] * (k1 + 1) / denom
            if score > 0:
                scored.append((score, memory.id))
        scored.sort(reverse=True)
        return [memory_id for _, memory_id in scored]

    @staticmethod
    def _rerank_overlap(query_tokens: set[str], memory: MemoryRecord) -> float:
        terms = set(tokenize(f"{memory.title} {memory.content}"))
        title_terms = set(tokenize(memory.title))
        content_overlap = len(query_tokens & terms) / max(len(query_tokens), 1)
        title_overlap = len(query_tokens & title_terms) / max(len(query_tokens), 1)
        return content_overlap * 0.002 + title_overlap * 0.05
