from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from models import MemoryInput, MemoryRecord, UpdatePlan


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryStore:
    """SQLite source of truth for memories, revisions, links, and trace events."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path or os.getenv("LEARNING_AGENT_DB", "learning_agent.db"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source_text TEXT NOT NULL,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    confidence REAL NOT NULL DEFAULT 1,
                    revision INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'active',
                    supersedes_id TEXT REFERENCES memories(id),
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_memories_title ON memories(title);
                CREATE INDEX IF NOT EXISTS idx_memories_status ON memories(status);
                CREATE TABLE IF NOT EXISTS memory_revisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    memory_id TEXT NOT NULL REFERENCES memories(id),
                    revision INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    source_text TEXT NOT NULL,
                    change_reason TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(memory_id, revision)
                );
                CREATE TABLE IF NOT EXISTS memory_links (
                    source_id TEXT NOT NULL REFERENCES memories(id),
                    target_id TEXT NOT NULL REFERENCES memories(id),
                    relation TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY(source_id, target_id, relation)
                );
                CREATE TABLE IF NOT EXISTS agent_traces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trace_id TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_agent_traces_id ON agent_traces(trace_id, id);
                CREATE TABLE IF NOT EXISTS unanswered_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trace_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memory_interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trace_id TEXT NOT NULL,
                    memory_id TEXT NOT NULL REFERENCES memories(id),
                    action TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_memory_interactions ON memory_interactions(memory_id, created_at);
                """
            )
            # Keep knowledge and pending-question data created by the original prototype.
            tables = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if "knowledge_points" in tables:
                for row in conn.execute("SELECT id,name,created_at FROM knowledge_points").fetchall():
                    legacy_source = f"legacy:knowledge_point:{row['id']}"
                    exists = conn.execute("SELECT 1 FROM memories WHERE source_text=?", (legacy_source,)).fetchone()
                    if not exists:
                        legacy_id = str(uuid.uuid4())
                        created_at = row["created_at"] or _utc_now()
                        conn.execute(
                            "INSERT INTO memories(id,kind,title,content,source_text,tags_json,confidence,revision,status,created_at) VALUES(?,?,?,?,?,'[]',0.5,1,'active',?)",
                            (legacy_id, "concept", row["name"], row["name"], legacy_source, created_at),
                        )
                        conn.execute(
                            "INSERT INTO memory_revisions(memory_id,revision,content,source_text,change_reason,created_at) VALUES(?,1,?,?,?,?)",
                            (legacy_id, row["name"], legacy_source, "legacy migration", created_at),
                        )
            if "pending_questions" in tables:
                for row in conn.execute("SELECT id,question,status,created_at FROM pending_questions").fetchall():
                    exists = conn.execute("SELECT 1 FROM unanswered_questions WHERE question=?", (row["question"],)).fetchone()
                    if not exists:
                        conn.execute(
                            "INSERT INTO unanswered_questions(trace_id,question,status,created_at) VALUES('legacy',?,?,?)",
                            (row["question"], "pending", row["created_at"] or _utc_now()),
                        )

    @staticmethod
    def _record(row: sqlite3.Row) -> MemoryRecord:
        return MemoryRecord(
            id=row["id"], kind=row["kind"], title=row["title"], content=row["content"],
            source_text=row["source_text"], tags=json.loads(row["tags_json"]),
            confidence=row["confidence"], revision=row["revision"], status=row["status"],
            supersedes_id=row["supersedes_id"], created_at=row["created_at"],
        )

    def get(self, memory_id: str) -> MemoryRecord | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id=?", (memory_id,)).fetchone()
        return self._record(row) if row else None

    def list_memories(self, active_only: bool = True) -> list[MemoryRecord]:
        query = "SELECT * FROM memories" + (" WHERE status='active'" if active_only else "") + " ORDER BY created_at, id"
        with self.connection() as conn:
            rows = conn.execute(query).fetchall()
        return [self._record(row) for row in rows]

    def plan_update(self, item: MemoryInput) -> UpdatePlan:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT id, content FROM memories WHERE title=? AND status='active'", (item.title,)
            ).fetchall()
        conflicts = [row["id"] for row in rows if row["content"].strip() != item.content.strip()]
        return UpdatePlan(
            allowed=not conflicts,
            conflict_ids=conflicts,
            reason="no conflicting active memory" if not conflicts else "content differs from an active memory; explicit correction approval required",
        )

    def add_memory(self, item: MemoryInput, trace_id: str, *, approve_correction: bool = False) -> MemoryRecord:
        plan = self.plan_update(item)
        if plan.conflict_ids and not approve_correction:
            raise ValueError(f"memory conflict: {', '.join(plan.conflict_ids)}")

        created_at = _utc_now()
        new_id = str(uuid.uuid4())
        previous = self.get(plan.conflict_ids[0]) if plan.conflict_ids else None
        revision = (previous.revision + 1) if previous else 1
        with self.connection() as conn:
            if previous:
                conn.execute("UPDATE memories SET status='superseded' WHERE id=?", (previous.id,))
            conn.execute(
                """INSERT INTO memories
                   (id,kind,title,content,source_text,tags_json,confidence,revision,status,supersedes_id,created_at)
                   VALUES (?,?,?,?,?,?,?,?, 'active', ?, ?)""",
                (new_id, item.kind.value, item.title, item.content, item.source_text,
                 json.dumps(item.tags, ensure_ascii=False), item.confidence, revision,
                 previous.id if previous else None, created_at),
            )
            conn.execute(
                "INSERT INTO memory_revisions(memory_id,revision,content,source_text,change_reason,created_at) VALUES(?,?,?,?,?,?)",
                (new_id, revision, item.content, item.source_text,
                 "correction" if previous else "initial capture", created_at),
            )
            if previous:
                conn.execute(
                    "INSERT INTO memory_links(source_id,target_id,relation,created_at) VALUES(?,?,?,?)",
                    (new_id, previous.id, "corrects", created_at),
                )
            for row in conn.execute("SELECT id,tags_json FROM memories WHERE status='active' AND id<>?", (new_id,)).fetchall():
                other_tags = set(json.loads(row["tags_json"]))
                if other_tags.intersection(item.tags):
                    conn.execute(
                        "INSERT OR IGNORE INTO memory_links(source_id,target_id,relation,created_at) VALUES(?,?,?,?)",
                        (new_id, row["id"], "shares_tag", created_at),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO memory_links(source_id,target_id,relation,created_at) VALUES(?,?,?,?)",
                        (row["id"], new_id, "shares_tag", created_at),
                    )
            self._trace(conn, trace_id, "MEMORY_SYNC", {"memory_id": new_id, "revision": revision})
        result = self.get(new_id)
        assert result is not None
        return result

    def link(self, source_id: str, target_id: str, relation: str = "related_to") -> None:
        if source_id == target_id:
            return
        with self.connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO memory_links(source_id,target_id,relation,created_at) VALUES(?,?,?,?)",
                (source_id, target_id, relation, _utc_now()),
            )
            conn.execute(
                "INSERT OR IGNORE INTO memory_links(source_id,target_id,relation,created_at) VALUES(?,?,?,?)",
                (target_id, source_id, relation, _utc_now()),
            )

    def neighbors(self, memory_id: str) -> list[str]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT target_id FROM memory_links WHERE source_id=? ORDER BY relation,target_id", (memory_id,)
            ).fetchall()
        return [row["target_id"] for row in rows]

    def trace(self, trace_id: str, stage: str, payload: dict) -> None:
        with self.connection() as conn:
            self._trace(conn, trace_id, stage, payload)

    @staticmethod
    def _trace(conn: sqlite3.Connection, trace_id: str, stage: str, payload: dict) -> None:
        conn.execute(
            "INSERT INTO agent_traces(trace_id,stage,payload_json,created_at) VALUES(?,?,?,?)",
            (trace_id, stage, json.dumps(payload, ensure_ascii=False, sort_keys=True), _utc_now()),
        )

    def traces(self, trace_id: str) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT stage,payload_json,created_at FROM agent_traces WHERE trace_id=? ORDER BY id", (trace_id,)
            ).fetchall()
        return [{"stage": row["stage"], "payload": json.loads(row["payload_json"]), "created_at": row["created_at"]} for row in rows]

    def add_unanswered(self, trace_id: str, question: str) -> int:
        with self.connection() as conn:
            cursor = conn.execute(
                "INSERT INTO unanswered_questions(trace_id,question,created_at) VALUES(?,?,?)",
                (trace_id, question, _utc_now()),
            )
            return int(cursor.lastrowid)

    def unanswered(self) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT id,trace_id,question,status,created_at FROM unanswered_questions WHERE status='pending' ORDER BY id"
            ).fetchall()
        return [dict(row) for row in rows]

    def record_interaction(self, trace_id: str, memory_id: str, action: str = "query") -> None:
        with self.connection() as conn:
            conn.execute(
                "INSERT INTO memory_interactions(trace_id,memory_id,action,created_at) VALUES(?,?,?,?)",
                (trace_id, memory_id, action, _utc_now()),
            )

    def progress(self) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT m.id,m.title,m.kind,COUNT(i.id) AS ask_count,MAX(i.created_at) AS last_seen
                   FROM memories m LEFT JOIN memory_interactions i ON i.memory_id=m.id
                   WHERE m.status='active' GROUP BY m.id ORDER BY ask_count DESC,m.created_at"""
            ).fetchall()
        return [{**dict(row), "status": "REVIEWING" if row["ask_count"] >= 3 else "LEARNING"} for row in rows]
