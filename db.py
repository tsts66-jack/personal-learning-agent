import sqlite3

DB_NAME = "learning_agent.db"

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

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            trace_id TEXT PRIMARY KEY,
            question TEXT NOT NULL,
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

def list_events(conn):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT trace_id, stage, content, timestamp FROM trace_events"
    )
    return cursor.fetchall()

def save_session(conn, trace_id, question, created_at):
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (trace_id, question, created_at) VALUES (?, ?, ?)",
        (trace_id, question, created_at)
    )
    conn.commit()