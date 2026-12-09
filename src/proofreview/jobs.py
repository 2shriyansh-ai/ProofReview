from __future__ import annotations

import json
import sqlite3
import time
import uuid
from pathlib import Path

from pydantic import BaseModel


class ReviewJob(BaseModel):
    id: str
    repository: str
    base: str
    head: str
    attempts: int = 0
    status: str = "queued"


class JobQueue:
    """Small durable SQLite queue for one-host deployments and development."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, timeout=30, isolation_level=None, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, dedupe_key TEXT UNIQUE, status TEXT, payload TEXT, attempts INTEGER DEFAULT 0, available_at REAL, error TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )

    def enqueue(self, repository: str, base: str, head: str) -> str:
        dedupe = f"{Path(repository).resolve()}:{base}:{head}"
        job_id = str(uuid.uuid4())
        self.connection.execute(
            "INSERT OR IGNORE INTO jobs(id,dedupe_key,status,payload,available_at) VALUES(?,?,?,?,?)",
            (job_id, dedupe, "queued", json.dumps({"repository": repository, "base": base, "head": head}), time.time()),
        )
        row = self.connection.execute("SELECT id FROM jobs WHERE dedupe_key=?", (dedupe,)).fetchone()
        return row[0]

    def claim(self) -> ReviewJob | None:
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            row = self.connection.execute(
                "SELECT id,payload,attempts FROM jobs WHERE status='queued' AND available_at<=? ORDER BY created_at LIMIT 1",
                (time.time(),),
            ).fetchone()
            if not row:
                self.connection.execute("COMMIT")
                return None
            self.connection.execute(
                "UPDATE jobs SET status='running', attempts=attempts+1, updated_at=CURRENT_TIMESTAMP WHERE id=?", (row[0],)
            )
            self.connection.execute("COMMIT")
        except Exception:
            self.connection.execute("ROLLBACK")
            raise
        payload = json.loads(row[1])
        return ReviewJob(id=row[0], attempts=row[2] + 1, status="running", **payload)

    def complete(self, job_id: str) -> None:
        self.connection.execute("UPDATE jobs SET status='completed', updated_at=CURRENT_TIMESTAMP WHERE id=?", (job_id,))

    def fail(self, job: ReviewJob, error: str, maximum_attempts: int = 3) -> None:
        status = "failed" if job.attempts >= maximum_attempts else "queued"
        delay = min(60, 2 ** job.attempts)
        self.connection.execute(
            "UPDATE jobs SET status=?, available_at=?, error=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, time.time() + delay, error[:2000], job.id),
        )

    def status(self, job_id: str) -> dict | None:
        row = self.connection.execute(
            "SELECT id,status,attempts,error,created_at,updated_at FROM jobs WHERE id=?", (job_id,)
        ).fetchone()
        if not row:
            return None
        return dict(zip(("id", "status", "attempts", "error", "created_at", "updated_at"), row))
