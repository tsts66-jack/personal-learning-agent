import sqlite3

DB_NAME = "learning_agent.db"

# 初始化数据库和表
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trace_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id TEXT NOT NULL,
            stage TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn

# 写入一条溯源事件
def save_event(conn, event):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO trace_events (trace_id, stage, content, timestamp) VALUES (?, ?, ?, ?)",
        (event.trace_id, event.stage, event.content, event.timestamp)
    )
    conn.commit()

# 读出全部事件
def list_events(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT trace_id, stage, content, timestamp FROM trace_events"
    )
    return cursor.fetchall()