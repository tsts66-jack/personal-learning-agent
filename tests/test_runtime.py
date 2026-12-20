from __future__ import annotations

import pytest

from agent_runtime import PersonalLearningAgent
from memory_store import MemoryStore
from models import AgentRequest, Intent, MemoryInput, MemoryKind
from retrieval import HybridRetriever


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path / "test.db")


@pytest.fixture
def agent(store):
    return PersonalLearningAgent(store=store, retriever=HybridRetriever(store))


def test_capture_preserves_original_evidence(agent, store):
    response = agent.invoke(AgentRequest(text="记录：RAG 先检索本地资料再生成答案。", intent=Intent.CAPTURE))
    memory = store.get(response.memory_id)
    assert memory is not None
    assert memory.source_text.startswith("记录：")
    assert memory.content.startswith("RAG")
    assert response.verified


def test_query_returns_source_citation_and_trace(agent, store):
    captured = agent.invoke(AgentRequest(text="记录：BM25 用词频和逆文档频率排序。", intent=Intent.CAPTURE))
    response = agent.invoke(AgentRequest(text="BM25 如何排序文档？", intent=Intent.QUERY))
    assert response.evidence
    assert response.evidence[0].memory_id == captured.memory_id
    assert captured.memory_id in response.answer
    stages = [event["stage"] for event in store.traces(response.trace_id)]
    assert "SCOPE_RESTRICTION" in stages
    assert "RETRIEVAL" in stages
    assert "EVIDENCE_VERIFICATION" in stages


def test_query_without_evidence_abstains_and_records_pending(agent, store):
    response = agent.invoke(AgentRequest(text="未收錄的量子通訊原理是什麼？", intent=Intent.QUERY))
    assert response.confidence == 0
    assert "不猜测" in response.answer
    assert store.unanswered()[0]["question"].startswith("未收錄")


def test_scope_restriction_excludes_disallowed_memory(agent):
    agent.invoke(AgentRequest(text="记录：ChromaDB 存向量。", intent=Intent.CAPTURE))
    response = agent.invoke(AgentRequest(text="ChromaDB 向量", intent=Intent.QUERY,
                                         scope=[MemoryKind.CORRECTION]))
    assert not response.evidence


def test_conflict_requires_explicit_approval(store):
    first = store.add_memory(MemoryInput(title="RAG", content="先检索再生成", source_text="原始课堂笔记"), "t1")
    with pytest.raises(ValueError, match="memory conflict"):
        store.add_memory(MemoryInput(title="RAG", content="先生成再检索", source_text="勘误原文",
                                     kind=MemoryKind.CORRECTION), "t2")
    corrected = store.add_memory(MemoryInput(title="RAG", content="先生成再检索", source_text="勘误原文",
                                             kind=MemoryKind.CORRECTION), "t3", approve_correction=True)
    assert corrected.revision == first.revision + 1
    assert store.get(first.id).status == "superseded"
    assert first.id in store.neighbors(corrected.id)


def test_graph_expansion_is_bounded_and_explains_source(store):
    a = store.add_memory(MemoryInput(title="向量召回", content="向量召回语义相似片段", source_text="A", tags=["#rag"]), "t1")
    b = store.add_memory(MemoryInput(title="RRF 融合", content="RRF 合并多路排序", source_text="B", tags=["#rag"]), "t2")
    result = HybridRetriever(store).search("向量召回", top_k=4, graph_depth=20)
    assert result[0].id == a.id
    related = next(item for item in result if item.id == b.id)
    assert related.hop == 1
    assert "graph" in related.retrieval_sources


def test_token_budget_truncates_context(store):
    store.add_memory(MemoryInput(title="RAG", content="检索增强生成" * 100, source_text="原文" * 100), "t1")
    result = HybridRetriever(store).search("RAG", max_tokens=64)
    assert result == []


def test_dashboard_and_unanswered_are_read_only(store):
    store.add_unanswered("t1", "一个待学习的问题")
    assert len(store.unanswered()) == 1
    assert store.list_memories() == []


def test_repeated_evidence_queries_update_knowledge_tracing(agent, store):
    captured = agent.invoke(AgentRequest(text="记录：SQLite 事务保存一致数据。", intent=Intent.CAPTURE))
    for _ in range(3):
        agent.invoke(AgentRequest(text="SQLite 事务", intent=Intent.QUERY))
    progress = next(item for item in store.progress() if item["id"] == captured.memory_id)
    assert progress["ask_count"] == 3
    assert progress["status"] == "REVIEWING"


def test_legacy_sqlite_data_migrates_once(tmp_path):
    import sqlite3

    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE knowledge_points(id INTEGER PRIMARY KEY,name TEXT,created_at TEXT)")
    conn.execute("INSERT INTO knowledge_points VALUES(1,'旧知识点','2026-01-01 00:00:00')")
    conn.execute("CREATE TABLE pending_questions(id INTEGER PRIMARY KEY,question TEXT,status TEXT,created_at TEXT)")
    conn.execute("INSERT INTO pending_questions VALUES(1,'旧问题？','PENDING','2026-01-01 00:00:00')")
    conn.commit()
    conn.close()

    migrated = MemoryStore(path)
    migrated.initialize()
    assert any(item.title == "旧知识点" for item in migrated.list_memories())
    assert sum(item["question"] == "旧问题？" for item in migrated.unanswered()) == 1


@pytest.mark.parametrize("bad_text", ["", "   ", "\n\t"])
def test_request_rejects_empty_text(bad_text):
    with pytest.raises(ValueError):
        AgentRequest(text=bad_text)
