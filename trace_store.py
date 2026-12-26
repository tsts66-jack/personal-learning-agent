import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from memory_store import DB_PATH


def init_trace_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS traces (
                trace_id TEXT PRIMARY KEY,
                query TEXT NOT NULL,
                evidence TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def save_trace(query, results):
    trace_id = str(uuid4())

    evidence = []

    for memory, score in results:
        memory_id, title, content, source, kind = memory

        evidence.append({
            "memory_id": memory_id,
            "title": title,
            "content": content,
            "source": source,
            "kind": kind,
            "score": score
        })

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO traces
            (trace_id, query, evidence, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            trace_id,
            query,
            json.dumps(evidence, ensure_ascii=False),
            datetime.now(timezone.utc).isoformat()
        ))

    return trace_id

def get_trace(trace_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute(
            """
            SELECT trace_id, query, evidence, created_at
            FROM traces
            WHERE trace_id = ?
            """,
            (trace_id,)
        ).fetchone()

    if row is None:
        return None

    return {
        "trace_id": row["trace_id"],
        "query": row["query"],
        "evidence": json.loads(row["evidence"]),
        "created_at": row["created_at"]
    }