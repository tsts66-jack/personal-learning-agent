import sys
import uuid

from db import (
    init_db,
    get_conn,
    now_str,
    save_session,
    save_event,
    save_pending_question,
    find_knowledge_by_keyword,
    link_question_to_knowledge,
    upsert_knowledge_progress,
    list_dashboard,
)
from answer import build_hit_answer, build_no_evidence_answer


def show_dashboard():
    conn = get_conn()
    rows = list_dashboard(conn)
    conn.close()

    print("知识点 | 提问次数 | 状态")
    if not rows:
        print("暂无学习记录")
        return

    for row in rows:
        print(f"{row['name']} | {row['ask_count']} | {row['status']}")


def run_interactive():
    init_db()
    conn = get_conn()

    trace_id = str(uuid.uuid4())
    started_at = now_str()
    session_id = save_session(conn, started_at)
    save_event(
        conn,
        trace_id,
        "SESSION_START",
        f"session_id={session_id}",
    )
    conn.commit()

    question = input("请输入你的问题: ").strip()
    if not question:
        print("问题不能为空")
        conn.close()
        return

    save_event(conn, trace_id, "CAPTURE", question)

    matched = find_knowledge_by_keyword(conn, question)

    if not matched:
        pending_id = save_pending_question(conn, question, "PENDING")
        save_event(
            conn,
            trace_id,
            "REFLECT",
            f"no reliable local evidence, pending_questions id={pending_id}",
        )
        conn.commit()

        print(build_no_evidence_answer())
        conn.close()
        return

    kp = matched[0]
    link_question_to_knowledge(conn, question, kp["id"])
    ask_count, status = upsert_knowledge_progress(conn, kp["id"])

    save_event(
        conn,
        trace_id,
        "ANSWER",
        f"命中 knowledge_point_id={kp['id']}, count={ask_count}, status={status}",
    )
    save_event(
        conn,
        trace_id,
        "UPDATE",
        "knowledge progress updated",
    )
    conn.commit()

    print(build_hit_answer(kp["name"], ask_count, status))
    conn.close()


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "dashboard":
        show_dashboard()
        return

    run_interactive()


if __name__ == "__main__":
    main()