import sqlite3
from contextlib import closing
from pathlib import Path

from models import Memory


DB_PATH = Path(__file__).with_name("learning_agent.db")


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(title, content)
                )
            """)


def save_memory(memory: Memory) -> bool:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        with conn:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO memories
                (title, content, source, kind)
                VALUES (?, ?, ?, ?)
            """, (
                memory.title,
                memory.content,
                memory.source,
                memory.kind.value

            ))

            return cursor.rowcount == 1


def search_memory(keyword: str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.execute("""
            SELECT id, title, content, source, kind
            FROM memories
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY id DESC
        """, (f"%{keyword}%", f"%{keyword}%"))

        return cursor.fetchall()

def list_memories():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT id, title, content, source, kind FROM memories"
        )
        return cursor.fetchall()
