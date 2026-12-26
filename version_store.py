import sqlite3
from datetime import datetime, timezone

from memory_store import DB_PATH


def init_version_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                memory_id INTEGER NOT NULL,
                version INTEGER NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(memory_id, version)
            )
        """)


def revise_memory(memory_id, new_content, source, reason):
    if not new_content.strip() or not source.strip() or not reason.strip():
        raise ValueError("内容、来源和修订原因不能为空")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("BEGIN IMMEDIATE")

        memory = conn.execute(
            "SELECT content, source FROM memories WHERE id = ?",
            (memory_id,)
        ).fetchone()

        if memory is None:
            raise ValueError("知识记忆不存在")

        if memory[0] == new_content:
            raise ValueError("新内容与当前内容相同")

        row = conn.execute(
            """
            SELECT MAX(version)
            FROM memory_versions
            WHERE memory_id = ?
            """,
            (memory_id,)
        ).fetchone()

        now = datetime.now(timezone.utc).isoformat()

        if row[0] is None:
            conn.execute(
                """
                INSERT INTO memory_versions
                (memory_id, version, content, source, reason, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (memory_id, 1, memory[0], memory[1], "初始内容快照", now)
            )
            current_version = 1
        else:
            current_version = row[0]

        new_version = current_version + 1

        conn.execute(
            """
            INSERT INTO memory_versions
            (memory_id, version, content, source, reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (memory_id, new_version, new_content, source, reason, now)
        )

        conn.execute(
            "UPDATE memories SET content = ?, source = ? WHERE id = ?",
            (new_content, source, memory_id)
        )

    return new_version


def get_versions(memory_id):
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute(
            """
            SELECT version, content, source, reason, created_at
            FROM memory_versions
            WHERE memory_id = ?
            ORDER BY version
            """,
            (memory_id,)
        ).fetchall()