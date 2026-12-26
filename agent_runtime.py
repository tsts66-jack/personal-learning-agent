from runtime_budget import RuntimeBudget, check_retrieval_budget
from intent_classifier import classify_query
from query_cache import cached_hybrid_search as hybrid_search
from evidence_verification import verify_citations
from context_assembly import (
    compile_policy,
    assemble_context,
    assemble_with_token_budget
)
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, Field

from graph_retrieval import graph_search


class QueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)


class AgentState(TypedDict, total=False):
    query: str
    intent: str
    intent_source: str
    results: list[Any]
    origins: dict[int, dict]
    verified: bool
    message: str
    policy: dict
    context: str
    used_ids: list[int]
    context_chars: int
    answer: str
    citation_check: dict
    retrieval_calls: int
    budget: dict
    context_tokens: int


def validate_query(state: AgentState):
    request = QueryRequest(query=state["query"].strip())

    return {"query": request.query}


def classify_intent(state: AgentState):
    intent, source = classify_query(state["query"])

    return {
        "intent": intent,
        "intent_source": source
    }


def route_intent(state: AgentState):
    return state["intent"]

def run_retrieval(state: AgentState, depth: int):
    budget = RuntimeBudget(**state.get("budget", {}))
    calls = state.get("retrieval_calls", 0)

    if not check_retrieval_budget(budget, calls):
        return {
            "results": [],
            "origins": {},
            "message": "检索次数达到上限"
        }

    depth = min(max(depth, 0), budget.max_graph_depth)

    results, origins = hybrid_search(
        state["query"],
        limit=budget.max_results,
        max_depth=depth
    )

    return {
        "results": results,
        "origins": origins,
        "retrieval_calls": calls + 1
    }
def retrieve_direct(state: AgentState):
    return run_retrieval(state, depth=0)


def retrieve_related(state: AgentState):
    return run_retrieval(state, depth=1)


def retrieve_multi_hop(state: AgentState):
    return run_retrieval(state, depth=2)


def verify_evidence(state: AgentState):
    results = state.get("results", [])
    origins = state.get("origins", {})

    # 普通知识查询的实验性相关性阈值
    if state.get("intent") == "lookup":
        min_score = 0.5

        results = [
            (memory, score)
            for memory, score in results
            if origins.get(memory[0], {}).get(
                "cross_encoder_score", float("-inf")
            ) >= min_score
        ]

    if not results:
        return {
            "results": [],
            "origins": {},
            "verified": False,
            "message": "没有找到足够相关的学习证据"
        }

    for memory, score in results:
        if memory[0] not in origins:
            return {
                "results": [],
                "origins": {},
                "verified": False,
                "message": "证据缺少召回来源"
            }

    valid_ids = {memory[0] for memory, _ in results}

    return {
        "results": results,
        "origins": {
            memory_id: origin
            for memory_id, origin in origins.items()
            if memory_id in valid_ids
        },
        "verified": True,
        "message": "证据相关性与结构检查通过"
    }

def compile_policy_node(state: AgentState):
    policy = compile_policy(state["intent"])

    return {"policy": policy}


def assemble_context_node(state: AgentState):
    if not state.get("verified", False):
        return {
            "context": "",
            "used_ids": [],
            "context_chars": 0,
            "context_tokens": 0
        }

    budget = RuntimeBudget(**state.get("budget", {}))

    return assemble_with_token_budget(
        state.get("results", []),
        state["policy"],
        budget.max_context_tokens
    )
def draft_answer_node(state: AgentState):
    budget = RuntimeBudget(**state.get("budget", {}))
    results = state.get("results", [])
    used_ids = set(state.get("used_ids", []))

    lines = ["根据本次检索到的学习记忆："]
    total_chars = len(lines[0])

    for memory, score in results:
        memory_id, title, content, source, kind = memory

        if memory_id not in used_ids:
            continue

        line = f"{title}：{content} [{memory_id}]"

        if total_chars + len(line) + 1 > budget.max_output_chars:
            continue

        lines.append(line)
        total_chars += len(line) + 1

    if len(lines) == 1:
        return {"answer": "当前没有足够相关且符合预算的学习证据。"}

    return {"answer": "\n".join(lines)}


def verify_citations_node(state: AgentState):
    result = verify_citations(
        state.get("answer", ""),
        state.get("used_ids", [])
    )

    return {"citation_check": result.model_dump()}
def build_agent():
    workflow = StateGraph(AgentState)
    workflow.add_node("draft_answer", draft_answer_node)
    workflow.add_node("verify_citations", verify_citations_node)
    workflow.add_node("validate", validate_query)
    workflow.add_node("classify", classify_intent)
    workflow.add_node("policy", compile_policy_node)

    workflow.add_node("direct", retrieve_direct)
    workflow.add_node("related", retrieve_related)
    workflow.add_node("multi_hop", retrieve_multi_hop)

    workflow.add_node("verify", verify_evidence)
    workflow.add_node("assemble", assemble_context_node)

    workflow.add_edge(START, "validate")
    workflow.add_edge("validate", "classify")
    workflow.add_edge("classify", "policy")

    workflow.add_conditional_edges(
        "policy",
        route_intent,
        {
            "lookup": "direct",
            "related": "related",
            "multi_hop": "multi_hop"
        }
    )

    workflow.add_edge("direct", "verify")
    workflow.add_edge("related", "verify")
    workflow.add_edge("multi_hop", "verify")

    workflow.add_edge("verify", "assemble")
    workflow.add_edge("assemble", "draft_answer")
    workflow.add_edge("draft_answer", "verify_citations")
    workflow.add_edge("verify_citations", END)

    return workflow.compile()


def run_agent(query):
    agent = build_agent()

    return agent.invoke({
        "query": query,
        "retrieval_calls": 0,
        "budget": RuntimeBudget().model_dump()
    })