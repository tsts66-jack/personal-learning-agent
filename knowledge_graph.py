import sqlite3

from memory_store import DB_PATH


def init_graph_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_id INTEGER NOT NULL,
                to_id INTEGER NOT NULL,
                relation TEXT NOT NULL,
                UNIQUE(from_id, to_id, relation),
                FOREIGN KEY(from_id) REFERENCES memories(id),
                FOREIGN KEY(to_id) REFERENCES memories(id)
            )
        """)


def add_relation(from_id, to_id, relation):
    if from_id == to_id:
        raise ValueError("不能关联自己")

    allowed = {"related", "extends", "corrects"}

    if relation not in allowed:
        raise ValueError("关系类型无效")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        rows = conn.execute(
            "SELECT id FROM memories WHERE id IN (?, ?)",
            (from_id, to_id)
        ).fetchall()

        if len(rows) != 2:
            raise ValueError("记忆编号不存在")

        cursor = conn.execute("""
            INSERT OR IGNORE INTO memory_edges
            (from_id, to_id, relation)
            VALUES (?, ?, ?)
        """, (from_id, to_id, relation))

        return cursor.rowcount == 1


def get_neighbors(memory_id):
    with sqlite3.connect(DB_PATH) as conn:
        return conn.execute("""
            SELECT
                m.id,
                m.title,
                m.content,
                e.relation,
                e.from_id,
                e.to_id
            FROM memory_edges AS e
            JOIN memories AS m
              ON m.id = CASE
                  WHEN e.from_id = ? THEN e.to_id
                  ELSE e.from_id
              END
            WHERE e.from_id = ? OR e.to_id = ?
        """, (memory_id, memory_id, memory_id)).fetchall()