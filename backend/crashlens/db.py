"""SQLite persistence for disputes. The DB path is resolved per call so tests can redirect it."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .schemas import DisputeRecord

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"

SCHEMA = """
CREATE TABLE IF NOT EXISTS disputes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  case_id TEXT NOT NULL, fact_id TEXT NOT NULL, actor TEXT NOT NULL,
  old_value TEXT NOT NULL, new_value TEXT NOT NULL,
  evidence_type TEXT NOT NULL, evidence_sha256 TEXT,
  old_split REAL, new_split REAL, created_at TEXT NOT NULL,
  evidence_confidence REAL, outcome TEXT, note TEXT, voided_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_disputes_case ON disputes(case_id);
CREATE TABLE IF NOT EXISTS outcomes (
  case_id TEXT PRIMARY KEY, decided_by TEXT,
  decided_fault_A REAL, notes TEXT
);
"""


def db_path() -> Path:
    return Path(os.environ.get("CRASHLENS_DATA_DIR", DEFAULT_DATA_DIR)) / "crashlens.db"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # readers don't block the writer (concurrent requests)
    try:
        conn.executescript(SCHEMA)
        with conn:  # commit / rollback
            yield conn
    finally:
        conn.close()


def _record(row: sqlite3.Row) -> DisputeRecord:
    return DisputeRecord(
        id=row["id"],
        fact_id=row["fact_id"],
        actor=row["actor"],
        old_value=json.loads(row["old_value"]),
        new_value=json.loads(row["new_value"]),
        evidence_type=row["evidence_type"],
        evidence_confidence=row["evidence_confidence"],
        evidence_sha256=row["evidence_sha256"],
        outcome=row["outcome"],
        old_split=row["old_split"],
        new_split=row["new_split"],
        note=row["note"],
        created_at=row["created_at"],
    )


def active_disputes(case_id: str) -> list[DisputeRecord]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM disputes WHERE case_id = ? AND voided_at IS NULL ORDER BY id", (case_id,)
        ).fetchall()
    return [_record(r) for r in rows]


def insert_dispute(
    case_id: str,
    rec: dict,
    evidence_sha256: str | None,
) -> DisputeRecord:
    with connect() as c:
        cur = c.execute(
            "INSERT INTO disputes (case_id, fact_id, actor, old_value, new_value, evidence_type,"
            " evidence_sha256, old_split, new_split, created_at, evidence_confidence, outcome, note)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                case_id,
                rec["fact_id"],
                rec["actor"],
                json.dumps(rec["old_value"]),
                json.dumps(rec["new_value"]),
                rec["evidence_type"],
                evidence_sha256,
                rec["old_split"],
                rec["new_split"],
                now_iso(),
                rec["evidence_confidence"],
                rec["outcome"],
                rec["note"],
            ),
        )
        row = c.execute("SELECT * FROM disputes WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _record(row)


def void_disputes(case_id: str) -> int:
    with connect() as c:
        cur = c.execute(
            "UPDATE disputes SET voided_at = ? WHERE case_id = ? AND voided_at IS NULL",
            (now_iso(), case_id),
        )
    return cur.rowcount
