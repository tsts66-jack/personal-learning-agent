from __future__ import annotations

import json
import re
import uuid
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from config import settings
from llm_client import LLMClient
from memory_store import MemoryStore
from models import AgentRequest, AgentResponse, Evidence, Intent, MemoryInput, MemoryKind, RetrievedMemory
from prompt import build_llm_prompt
from reflect import verify_answer_citations
from retrieval import ChromaVectorIndex, HybridRetriever


class RuntimeState(TypedDict, total=False):
    request: AgentRequest
    trace_id: str
    intent: str
    response: AgentResponse


class PersonalLearningAgent:
    """Bounded LangGraph runtime for capture, trace, query, reflect, and update."""

    def __init__(self, store: MemoryStore | None = None, llm: LLMClient | None = None,
                 retriever: HybridRetriever | None = None) -> None:
        self.store = store or MemoryStore()
        self.llm = llm or LLMClient()
        vector_index = None
        if __import__("os").getenv("CHROMA_ENABLED", "0").lower() in {"1", "true", "yes"}:
            try:
                vector_index = ChromaVectorIndex(settings.chroma_path)
            except Exception:
                vector_index = None
        self.retriever = retriever or HybridRetriever(self.store, vector_index=vector_index)
        if self.retriever.vector_index:
            for memory in self.store.list_memories():
                self.retriever.index(memory)
        self.graph = self._build_graph()

    def invoke(self, request: AgentRequest | str) -> AgentResponse:
        if isinstance(request, str):
            request = AgentRequest(text=request)
        trace_id = str(uuid.uuid4())
        self.store.trace(trace_id, "CAPTURE", {"text": request.text})
        result = self.graph.invoke({"request": request, "trace_id": trace_id}, config={"recursion_limit": 12})
        return result["response"]

    def _build_graph(self):
        graph = StateGraph(RuntimeState)
        graph.add_node("classify", self._classify_node)
        graph.add_node("capture", self._capture_node)
        graph.add_node("query", self._query_node)
        graph.add_node("reflect", self._reflect_node)
        graph.add_node("update", self._update_node)
        graph.add_edge(START, "classify")
        graph.add_conditional_edges("classify", lambda state: state["intent"], {
            Intent.CAPTURE.value: "capture",
            Intent.QUERY.value: "query",
            Intent.REFLECT.value: "reflect",
            Intent.UPDATE.value: "update",
        })
        for node in ("capture", "query", "reflect", "update"):
            graph.add_edge(node, END)
        return graph.compile()

    @staticmethod
    def _rule_intent(text: str) -> Intent:
        value = text.strip().lower()
        if value.startswith(("/capture", "记录：", "记录:", "笔记：", "笔记:", "学习笔记：", "记下：")):
            return Intent.CAPTURE
        if value.startswith(("/update", "更正：", "更正:", "修正：", "修正:", "纠错：", "修订：")):
            return Intent.UPDATE
        if value.startswith(("/reflect", "复盘：", "复盘:", "反思：", "反思:", "总结学习：")):
            return Intent.REFLECT
        return Intent.QUERY

    def _classify_node(self, state: RuntimeState) -> dict:
        request = state["request"]
        intent = request.intent or PersonalLearningAgent._rule_intent(request.text)
        # The model may suggest intent; Pydantic enum validation constrains it and the rule remains fallback.
        if request.intent is None and settings.llm_enabled:
            try:
                raw = self.llm.chat(
                    "Classify the user's learning action. Return only one word: query, capture, reflect, update.",
                    request.text,
                ).lower().strip()
                intent = Intent(raw)
            except (ValueError, RuntimeError):
                pass
        self.store.trace(state["trace_id"], "INTENT_CLASSIFICATION", {"intent": intent.value})
        return {"intent": intent.value}

    def _capture_node(self, state: RuntimeState) -> dict:
        request, trace_id = state["request"], state["trace_id"]
        text = re.sub(r"^\s*(?:/capture|记录[:：]|笔记[:：]|学习笔记[:：]|记下[:：])\s*", "", request.text, flags=re.I)
        if not text:
            text = request.text
        kind = _memory_kind(text)
        title = _title(text)
        item = MemoryInput(kind=kind, title=title, content=text, source_text=request.text,
                           tags=_tags(text))
        try:
            memory = self.store.add_memory(item, trace_id, approve_correction=request.approve_correction)
        except ValueError as exc:
            response = AgentResponse(
                trace_id=trace_id, intent=Intent.CAPTURE,
                answer=f"发现与已有记忆冲突，未覆盖旧记录：{exc}。请使用“更正：...”明确修订，或通过 API 设置 approve_correction。",
                confidence=1, verified=True, events=["CAPTURE", "CONFLICT_CHECK"],
            )
            return {"response": response}
        self.retriever.index(memory)
        return {"response": AgentResponse(
            trace_id=trace_id, intent=Intent.CAPTURE,
            answer=f"已保存为 {memory.kind.value} 记忆“{memory.title}”，版本 v{memory.revision}。来源原文已保留。",
            confidence=1, verified=True, memory_id=memory.id,
            events=["CAPTURE", "CONFLICT_CHECK", "MEMORY_SYNC"],
        )}

    def _query_node(self, state: RuntimeState) -> dict:
        request, trace_id = state["request"], state["trace_id"]
        store, retriever = self.store, self.retriever
        store.trace(trace_id, "SCOPE_RESTRICTION", {"scope": [x.value for x in request.scope] if request.scope else "all"})
        store.trace(trace_id, "POLICY_COMPILATION", {"max_tokens": request.max_tokens, "top_k": request.top_k,
                                                       "max_graph_depth": settings.max_graph_depth})
        evidence_rows = retriever.search(request.text, scope=request.scope,
                                         top_k=min(request.top_k, settings.max_retrievals),
                                         graph_depth=settings.max_graph_depth, max_tokens=request.max_tokens)
        store.trace(trace_id, "CONTEXT_ASSEMBLY", {"evidence_count": len(evidence_rows),
                                                    "estimated_tokens": sum((len(x.content) + len(x.source_text)) // 4 for x in evidence_rows)})
        store.trace(trace_id, "RETRIEVAL", {"memory_ids": [item.id for item in evidence_rows],
                                             "sources": {item.id: item.retrieval_sources for item in evidence_rows}})
        if not evidence_rows:
            store.add_unanswered(trace_id, request.text)
            answer = "本地知识库没有足够的可追溯证据，因此我先不猜测；问题已加入待学习清单。"
            store.trace(trace_id, "EVIDENCE_VERIFICATION", {"verified": True, "reason": "abstained_without_evidence"})
            return {"response": AgentResponse(trace_id=trace_id, intent=Intent.QUERY, answer=answer,
                                                confidence=0, verified=True,
                                                events=["SCOPE_RESTRICTION", "RETRIEVAL", "EVIDENCE_VERIFICATION", "PENDING_QUESTION"])}

        for item in evidence_rows:
            store.record_interaction(trace_id, item.id)
        answer, verified = _grounded_answer(request.text, evidence_rows, self.llm,
                                            max_output_tokens=request.max_output_tokens)
        evidence = [Evidence(memory_id=row.id, title=row.title, quote=_quote(row.source_text),
                             source_text=row.source_text, revision=row.revision, score=row.score)
                    for row in evidence_rows]
        store.trace(trace_id, "REASONING", {"evidence_count": len(evidence_rows), "answer": answer})
        store.trace(trace_id, "EVIDENCE_VERIFICATION", {"verified": verified,
                                                         "cited_ids": [e.memory_id for e in evidence]})
        return {"response": AgentResponse(trace_id=trace_id, intent=Intent.QUERY, answer=answer,
                                            evidence=evidence, confidence=min(0.95, 0.55 + len(evidence_rows) * 0.08),
                                            verified=verified,
                                            events=["SCOPE_RESTRICTION", "POLICY_COMPILATION", "CONTEXT_ASSEMBLY",
                                                    "RETRIEVAL", "REASONING", "EVIDENCE_VERIFICATION"])}

    def _reflect_node(self, state: RuntimeState) -> dict:
        request, trace_id = state["request"], state["trace_id"]
        rows = self.retriever.search(request.text, scope=request.scope,
                                     top_k=min(request.top_k, settings.max_retrievals),
                                     graph_depth=settings.max_graph_depth,
                                     max_tokens=request.max_tokens)
        coverage = "有本地证据" if rows else "暂无本地证据"
        progress = self.store.progress()
        review_items = [item for item in progress if item["status"] == "REVIEWING"]
        review_hint = f"建议优先复习：{review_items[0]['title']}。" if review_items else "目前还没有需要重点复习的高频知识点。"
        answer = f"学习复盘：{coverage}。命中 {len(rows)} 条记忆；{review_hint}"
        self.store.trace(trace_id, "REFLECT", {"evidence_ids": [item.id for item in rows]})
        return {"response": AgentResponse(trace_id=trace_id, intent=Intent.REFLECT, answer=answer,
                                            evidence=[Evidence(memory_id=row.id, title=row.title,
                                                               quote=_quote(row.source_text), source_text=row.source_text,
                                                               revision=row.revision, score=row.score) for row in rows],
                                            confidence=0.7 if rows else 0.2, verified=True, events=["RETRIEVAL", "REFLECT"])}

    def _update_node(self, state: RuntimeState) -> dict:
        request, trace_id = state["request"], state["trace_id"]
        text = re.sub(r"^\s*(?:/update|更正[:：]|修正[:：]|纠错[:：]|修订[:：])\s*", "", request.text, flags=re.I)
        kind = MemoryKind.CORRECTION
        title = _title(text)
        item = MemoryInput(kind=kind, title=title, content=text, source_text=request.text, tags=_tags(text))
        store = self.store
        plan = store.plan_update(item)
        if plan.conflict_ids and not request.approve_correction:
            store.trace(trace_id, "UPDATE_CONFLICT", {"conflict_ids": plan.conflict_ids})
            answer = "检测到与现有记忆内容冲突；为保留认知修订轨迹，未自动覆盖。确认修订时请设置 approve_correction=true。"
            return {"response": AgentResponse(trace_id=trace_id, intent=Intent.UPDATE, answer=answer,
                                                confidence=1, verified=True, events=["CONFLICT_CHECK", "UPDATE_BLOCKED"],
                                                metadata={"conflict_ids": plan.conflict_ids})}
        memory = store.add_memory(item, trace_id, approve_correction=request.approve_correction)
        self.retriever.index(memory)
        return {"response": AgentResponse(trace_id=trace_id, intent=Intent.UPDATE,
                                            answer=f"已写入修订版本 v{memory.revision}，原始证据和修订关系均已保留。",
                                            confidence=1, verified=True, memory_id=memory.id,
                                            events=["CONFLICT_CHECK", "MEMORY_SYNC"])}


def _memory_kind(text: str) -> MemoryKind:
    lowered = text.lower()
    if any(word in lowered for word in ("更正", "修正", "之前错", "纠错")):
        return MemoryKind.CORRECTION
    if any(word in lowered for word in ("问题", "疑问", "为什么", "如何", "怎么")) or "?" in text or "？" in text:
        return MemoryKind.QUESTION
    if any(word in lowered for word in ("拓展", "延伸", "进一步", "联系到")):
        return MemoryKind.EXTENSION
    return MemoryKind.CONCEPT


def _title(text: str) -> str:
    clean = re.sub(r"^\s*(?:更正|修正|纠错|修订|记录|笔记|学习笔记)[:：]\s*", "", text)
    return re.split(r"[。！？!?\n；;]", clean, maxsplit=1)[0][:200].strip() or "未命名知识点"


def _tags(text: str) -> list[str]:
    return list(dict.fromkeys(re.findall(r"#[\w\u3400-\u9fff]+", text)))[:30]


def _quote(text: str, limit: int = 240) -> str:
    compact = " ".join(text.split())
    return compact if len(compact) <= limit else compact[:limit].rstrip() + "…"


def _grounded_answer(question: str, rows: list[RetrievedMemory], llm: LLMClient,
                     *, max_output_tokens: int = 512) -> tuple[str, bool]:
    if llm.enabled and settings.answer_mode == "llm":
        system, user = build_llm_prompt(question, rows)
        try:
            response = llm.chat(system, user, max_tokens=max_output_tokens)
            if verify_answer_citations(rows, response):
                return response, True
        except RuntimeError:
            pass
    selected = rows[:3]
    lines = ["根据本地记忆整理（仅供复习，原文证据可追溯）："]
    lines.extend(f"- {row.title}：{_quote(row.content, 320)} [{row.id}]" for row in selected)
    return "\n".join(lines), bool(selected)
