"""SQLite FTS5 episodic memory with recency decay."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path


class EpisodicStore:
    def __init__(self, path=":memory:"):
        self.path = str(path)
        self._lock = threading.Lock()
        self._memory = None
        if self.path == ":memory:":
            self._memory = sqlite3.connect(self.path, check_same_thread=False)
            self._memory.row_factory = sqlite3.Row
        conn = self._conn()
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '[]',
                importance REAL NOT NULL DEFAULT 1.0,
                created_at REAL NOT NULL
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS episodes_fts
              USING fts5(text, content='episodes', content_rowid='id');
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS episodes_ai AFTER INSERT ON episodes BEGIN
              INSERT INTO episodes_fts(rowid, text) VALUES(new.id, new.text);
            END;
            """
        )
        conn.commit()
        if self._memory is None:
            conn.close()

    def _conn(self):
        if self._memory is not None:
            return self._memory
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def add(self, text, tags=(), importance=1.0, created_at=None):
        ts = time.time() if created_at is None else float(created_at)
        with self._lock, self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO episodes(text,tags,importance,created_at) VALUES(?,?,?,?)",
                (text, json.dumps(list(tags)), float(importance), ts),
            )
            return cur.lastrowid

    def search(self, query, top_k=10, now=None, half_life_seconds=86400):
        now = time.time() if now is None else float(now)
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT e.id, e.text, e.tags, e.importance, e.created_at, bm25(episodes_fts) AS rank
                FROM episodes_fts f JOIN episodes e ON e.id=f.rowid
                WHERE episodes_fts MATCH ?
                ORDER BY rank ASC LIMIT ?
                """,
                (query, int(top_k) * 3),
            ).fetchall()
        scored = []
        for row in rows:
            age = max(0.0, now - row["created_at"])
            decay = 0.5 ** (age / float(half_life_seconds)) if half_life_seconds else 1.0
            relevance = 1.0 / (1.0 + abs(float(row["rank"])))
            score = relevance * decay * float(row["importance"])
            scored.append(
                {
                    "id": row["id"],
                    "text": row["text"],
                    "tags": json.loads(row["tags"]),
                    "importance": row["importance"],
                    "created_at": row["created_at"],
                    "score": round(score, 6),
                }
            )
        scored.sort(key=lambda item: -item["score"])
        return scored[: int(top_k)]

    def recent(self, limit=20):
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id,text,tags,importance,created_at FROM episodes "
                "ORDER BY created_at DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "text": r["text"],
                "tags": json.loads(r["tags"]),
                "importance": r["importance"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    def consolidate(self, similarity_threshold=0.8):
        # Merge exact/near-duplicate texts by keeping the most important row.
        with self._lock, self._conn() as conn:
            rows = conn.execute(
                "SELECT id,text,importance FROM episodes ORDER BY importance DESC"
            ).fetchall()
            seen = {}
            removed = 0
            for row in rows:
                key = " ".join(row["text"].lower().split())
                if key in seen:
                    conn.execute("DELETE FROM episodes WHERE id=?", (row["id"],))
                    removed += 1
                else:
                    seen[key] = row["id"]
            conn.commit()
            return removed
