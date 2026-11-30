"""Small SQLite-backed job store.

SQLite removes the process-local dictionary limitation and preserves job status
across API restarts. The rendering worker is still an in-process background
thread; use a dedicated queue/worker service for multi-instance execution.
"""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


def _database_path():
    return os.getenv("AUTOCLIP_JOB_DB", "data/autoclip-jobs.sqlite3")


@contextmanager
def _connect():
    path = Path(_database_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(path), timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA busy_timeout=30000")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def _now():
    return datetime.now(timezone.utc).isoformat()


def initialize():
    with _connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                progress INTEGER NOT NULL DEFAULT 0,
                stage TEXT NOT NULL,
                payload TEXT NOT NULL,
                result TEXT NOT NULL,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        # A process restart kills daemon threads. Do not leave those jobs
        # appearing to run forever; their original inputs remain in payload.
        db.execute("""
            UPDATE jobs
               SET status='interrupted', stage='worker_interrupted',
                   error='The API process restarted before this job completed.',
                   updated_at=?
             WHERE status IN ('queued', 'processing')
        """, (_now(),))


def create(job_id, request_payload):
    now = _now()
    with _connect() as db:
        db.execute(
            """INSERT INTO jobs
               (id,status,progress,stage,payload,result,error,created_at,updated_at)
               VALUES (?, 'queued', 0, 'queued', ?, '[]', NULL, ?, ?)""",
            (job_id, json.dumps(request_payload), now, now),
        )


def update(job_id, **fields):
    allowed = {"status", "progress", "stage", "clips", "error"}
    values = {key: value for key, value in fields.items() if key in allowed}
    if not values:
        return
    assignments = []
    params = []
    for key, value in values.items():
        column = "result" if key == "clips" else key
        assignments.append(f"{column}=?")
        params.append(json.dumps(value) if key == "clips" else value)
    assignments.append("updated_at=?")
    params.extend([_now(), job_id])
    with _connect() as db:
        db.execute(f"UPDATE jobs SET {', '.join(assignments)} WHERE id=?", params)


def get(job_id):
    with _connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "status": row["status"],
        "progress": row["progress"],
        "stage": row["stage"],
        "error": row["error"],
        "clips": json.loads(row["result"] or "[]"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
