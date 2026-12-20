from __future__ import annotations

import argparse
import json
import sys

from agent_runtime import PersonalLearningAgent
from memory_store import MemoryStore
from models import AgentRequest, Intent, MemoryKind


def _print_response(response, as_json: bool = False) -> None:
    if as_json:
        print(response.model_dump_json(indent=2))
        return
    print(response.answer)
    if response.evidence:
        print("\n证据：")
        for item in response.evidence:
            print(f"- [{item.memory_id}] {item.title} (v{item.revision}; {item.score:.4f})")
            print(f"  原文：{item.quote}")
    print(f"\ntrace_id: {response.trace_id} | verified={response.verified} | confidence={response.confidence:.2f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local-first Personal Learning Agent")
    sub = parser.add_subparsers(dest="command")
    for command in ("ask", "capture", "reflect", "update"):
        child = sub.add_parser(command)
        child.add_argument("text", nargs="+", help="Question, learning note, reflection, or correction")
        child.add_argument("--scope", choices=[kind.value for kind in MemoryKind], action="append")
        child.add_argument("--top-k", type=int, default=6)
        child.add_argument("--max-tokens", type=int, default=1200)
        child.add_argument("--max-output-tokens", type=int, default=512)
        child.add_argument("--approve-correction", action="store_true")
        child.add_argument("--json", action="store_true", dest="as_json")
    sub.add_parser("dashboard", help="Show active memory and pending question counts")
    trace = sub.add_parser("trace", help="Show the auditable event chain for a trace ID")
    trace.add_argument("trace_id")
    sub.add_parser("pending", help="List unanswered questions")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    store = MemoryStore()
    if args.command == "dashboard":
        memories = store.list_memories()
        counts = {kind.value: sum(item.kind == kind for item in memories) for kind in MemoryKind}
        print("知识记忆：" + json.dumps(counts, ensure_ascii=False))
        print(f"待学习问题：{len(store.unanswered())}")
        print("知识追踪：")
        for item in store.progress():
            print(f"- {item['title']} | 查询 {item['ask_count']} 次 | {item['status']}")
        return 0
    if args.command == "pending":
        for item in store.unanswered():
            print(f"#{item['id']} [{item['created_at']}] {item['question']}")
        if not store.unanswered():
            print("暂无待学习问题")
        return 0
    if args.command == "trace":
        print(json.dumps(store.traces(args.trace_id), ensure_ascii=False, indent=2))
        return 0

    text = " ".join(args.text)
    intent = {"ask": Intent.QUERY, "capture": Intent.CAPTURE,
              "reflect": Intent.REFLECT, "update": Intent.UPDATE}[args.command]
    request = AgentRequest(text=text, intent=intent,
                           scope=[MemoryKind(value) for value in args.scope] if args.scope else None,
                           top_k=args.top_k, max_tokens=args.max_tokens,
                           max_output_tokens=args.max_output_tokens,
                           approve_correction=args.approve_correction)
    response = PersonalLearningAgent(store=store).invoke(request)
    _print_response(response, args.as_json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
