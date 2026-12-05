"""
Small SQLite wrapper. A prototype like this doesn't need Postgres —
SQLite is built into Python and is plenty for storing simulation runs
and predictions so the dashboard can show history.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "hospital.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS simulation_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    inputs_json TEXT NOT NULL,
    results_json TEXT NOT NULL
);
"""


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        conn.commit()


def save_run(inputs: dict, results: list) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO simulation_runs (created_at, inputs_json, results_json) VALUES (?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), json.dumps(inputs), json.dumps(results)),
        )
        conn.commit()
        return cur.lastrowid


def recent_runs(limit: int = 20):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, created_at, inputs_json, results_json FROM simulation_runs "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "inputs": json.loads(r["inputs_json"]),
                "results": json.loads(r["results_json"]),
            }
            for r in rows
        ]
