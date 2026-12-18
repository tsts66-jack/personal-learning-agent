import sqlite3
from datetime import datetime


def init_db():
    conn = sqlite3.connect("learning_agent.db")
    cursor = conn.cursor()

    # 溯源事件表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trace_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            stage TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    # 会话表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            trace_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # 新增：待学习问题表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pending_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            question TEXT NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    return conn


def save_event(conn, event):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO trace_events (trace_id, stage, content, timestamp) VALUES (?, ?, ?, ?)",
        (event.trace_id, event.stage, event.content, event.timestamp)
    )
    conn.commit()


def save_session(conn, trace_id, question, created_at):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO sessions (trace_id, question, created_at) VALUES (?, ?, ?)",
        (trace_id, question, created_at)
    )
    conn.commit()


# 新增：保存待学习问题
def save_pending_question(conn, trace_id, question, reason):
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        """
        INSERT INTO pending_questions (trace_id, question, reason, status, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (trace_id, question, reason, "PENDING", now)
    )
    conn.commit()


# 新增：查看待学习清单
def list_pending_questions(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT trace_id, question, reason, status, created_at FROM pending_questions"
    )
    return cursor.fetchall()


def list_events(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT trace_id, stage, content, timestamp FROM trace_events ORDER BY id"
    )
    return cursor.fetchall()