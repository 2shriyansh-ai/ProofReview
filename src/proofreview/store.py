from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path

from .models import ReviewResult


class RunStore:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS runs (review_key TEXT PRIMARY KEY, status TEXT NOT NULL, payload TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS stages (review_key TEXT, stage TEXT, status TEXT, payload TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(review_key, stage))"
        )
        self.connection.commit()

    def checkpoint(self, review_key: str, stage: str, status: str, payload: dict | None = None) -> None:
        with self.lock:
            self.connection.execute(
                "INSERT INTO stages(review_key, stage, status, payload) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(review_key, stage) DO UPDATE SET status=excluded.status, payload=excluded.payload, updated_at=CURRENT_TIMESTAMP",
                (review_key, stage, status, json.dumps(payload or {})),
            )
            self.connection.commit()

    def save(self, review_key: str, result: ReviewResult) -> None:
        payload = result.model_dump_json()
        with self.lock:
            self.connection.execute(
                "INSERT INTO runs(review_key, status, payload) VALUES (?, ?, ?) "
                "ON CONFLICT(review_key) DO UPDATE SET status=excluded.status, payload=excluded.payload, updated_at=CURRENT_TIMESTAMP",
                (review_key, result.status, payload),
            )
            self.connection.commit()

    def get(self, review_key: str) -> ReviewResult | None:
        with self.lock:
            row = self.connection.execute("SELECT payload FROM runs WHERE review_key=?", (review_key,)).fetchone()
        return ReviewResult.model_validate_json(row[0]) if row and row[0] else None

    def list_runs(self) -> list[dict]:
        with self.lock:
            rows = self.connection.execute(
                "SELECT review_key, status, updated_at FROM runs ORDER BY updated_at DESC LIMIT 100"
            ).fetchall()
        return [{"review_key": row[0], "status": row[1], "updated_at": row[2]} for row in rows]
