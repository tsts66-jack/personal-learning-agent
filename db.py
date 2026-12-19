import sqlite3
from datetime import datetime

DB_PATH = "learning_agent.db"


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT,
            ended_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trace_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT,
            event_type TEXT,
            payload TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS pending_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS question_knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            knowledge_point_id INTEGER,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_progress (
            knowledge_point_id INTEGER PRIMARY KEY,
            ask_count INTEGER,
            first_seen_at TEXT,
            last_seen_at TEXT,
            status TEXT
        )
    """)

    conn.commit()
    conn.close()


def save_session(conn, started_at, ended_at=None):
    cur = conn.execute(
        "INSERT INTO sessions (started_at, ended_at) VALUES (?, ?)",
        (started_at, ended_at)
    )
    return cur.lastrowid


def save_event(conn, trace_id, event_type, payload):
    conn.execute(
        """
        INSERT INTO trace_events (trace_id, event_type, payload, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (trace_id, event_type, payload, now_str())
    )


def save_pending_question(conn, question, status="PENDING"):
    cur = conn.execute(
        """
        INSERT INTO pending_questions (question, status, created_at)
        VALUES (?, ?, ?)
        """,
        (question, status, now_str())
    )
    return cur.lastrowid


def find_knowledge_by_keyword(conn, question):
    """
    极简规则检索：问题里包含知识点名称就算命中。
    后面再换成 BM25，现在不引入新依赖。
    """
    rows = conn.execute(
        "SELECT id, name FROM knowledge_points ORDER BY id"
    ).fetchall()

    matched = []
    for row in rows:
        if row["name"] in question:
            matched.append(row)
    return matched


def add_knowledge_point(conn, name):
    existing = conn.execute(
        "SELECT id FROM knowledge_points WHERE name = ?", (name,)
    ).fetchone()
    if existing:
        return existing["id"]

    cur = conn.execute(
        "INSERT INTO knowledge_points (name, created_at) VALUES (?, ?)",
        (name, now_str())
    )
    return cur.lastrowid


def link_question_to_knowledge(conn, question, knowledge_point_id):
    conn.execute(
        """
        INSERT INTO question_knowledge (question, knowledge_point_id, created_at)
        VALUES (?, ?, ?)
        """,
        (question, knowledge_point_id, now_str())
    )


def upsert_knowledge_progress(conn, knowledge_point_id):
    row = conn.execute(
        """
        SELECT ask_count FROM knowledge_progress
        WHERE knowledge_point_id = ?
        """,
        (knowledge_point_id,)
    ).fetchone()

    current_time = now_str()

    if row is None:
        conn.execute(
            """
            INSERT INTO knowledge_progress
                (knowledge_point_id, ask_count, first_seen_at, last_seen_at, status)
            VALUES (?, 1, ?, ?, 'LEARNING')
            """,
            (knowledge_point_id, current_time, current_time)
        )
        return 1, "LEARNING"

    new_count = row["ask_count"] + 1
    new_status = "REVIEWING" if new_count >= 3 else "LEARNING"

    conn.execute(
        """
        UPDATE knowledge_progress
        SET ask_count = ?, last_seen_at = ?, status = ?
        WHERE knowledge_point_id = ?
        """,
        (new_count, current_time, new_status, knowledge_point_id)
    )
    return new_count, new_status


def list_dashboard(conn):
    """
    只读查询，不写库。
    """
    return conn.execute(
        """
        SELECT
            kp.name AS name,
            kp2.ask_count AS ask_count,
            kp2.status AS status
        FROM knowledge_progress kp2
        JOIN knowledge_points kp ON kp.id = kp2.knowledge_point_id
        ORDER BY kp2.ask_count DESC, kp.id
        """
    ).fetchall()