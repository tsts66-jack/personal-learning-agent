import sqlite3
from datetime import datetime

def upsert_knowledge_progress(conn, point_id, timestamp):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT ask_count
        FROM knowledge_progress
        WHERE knowledge_point_id = ?
    """, (point_id,))
    row = cursor.fetchone()

    if row is None:
        cursor.execute("""
            INSERT INTO knowledge_progress
                (knowledge_point_id, ask_count, first_seen_at, last_seen_at, status)
            VALUES (?, 1, ?, ?, 'LEARNING')
        """, (point_id, timestamp, timestamp))
    else:
        old_count = row[0]
        new_count = old_count + 1
        new_status = "REVIEWING" if new_count >= 3 else "LEARNING"

        cursor.execute("""
            UPDATE knowledge_progress
            SET ask_count = ?, last_seen_at = ?, status = ?
            WHERE knowledge_point_id = ?
        """, (new_count, timestamp, new_status, point_id))

# 删掉了函数内部的 conn.commit()，交给demo.py外层统一提交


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
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_progress (
    knowledge_point_id INTEGER PRIMARY KEY,
    ask_count INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'LEARNING'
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
            # 知识点表：存 RAG、向量检索这类知识点
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        )
    """)

    # 问题和知识点的关联表：一次提问(trace_id)对应哪个知识点
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS question_knowledge (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            knowledge_point_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (knowledge_point_id) REFERENCES knowledge_points(id)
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
# 新增知识点；如果已经存在，就直接返回原来的 id
def add_knowledge_point(conn, name):
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cursor.execute(
            "INSERT INTO knowledge_points (name, created_at) VALUES (?, ?)",
            (name, now)
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        # 名字有唯一约束，重复时查已有 id
        cursor.execute(
            "SELECT id FROM knowledge_points WHERE name = ?",
            (name,)
        )
        row = cursor.fetchone()
        return row[0]


# 把一次提问 trace_id 和某个知识点绑定
def link_question_to_knowledge(conn, trace_id, knowledge_point_id):
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        """
        INSERT INTO question_knowledge
            (trace_id, knowledge_point_id, created_at)
        VALUES (?, ?, ?)
        """,
        (trace_id, knowledge_point_id, now)
    )
    conn.commit()


# 查看所有知识点
def list_knowledge_points(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM knowledge_points ORDER BY id")
    return cursor.fetchall()

def list_knowledge_progress(conn):
    cursor = conn.cursor()

    cursor.execute("""
    SELECT
        kp.knowledge_point_id,
        k.name,
        kp.ask_count,
        kp.first_seen_at,
        kp.last_seen_at,
        kp.status
    FROM knowledge_progress kp
    JOIN knowledge_points k
        ON kp.knowledge_point_id = k.id
    ORDER BY kp.last_seen_at DESC
    """)

    return cursor.fetchall()