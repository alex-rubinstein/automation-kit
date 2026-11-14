"""Local memory of the project: one SQLite file (data/state.db).

Four tables:
- actions    every action an automation proposed, and what happened to it
- audit      append-only history (the database itself refuses edits and deletions)
- llm_calls  one row per call to the AI model, with its cost
- seen_items inputs already processed, so the same email is not handled twice

This file only stores and reads. The safety decisions live in core/actions.py.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    idempotency_key TEXT NOT NULL UNIQUE,
    automation TEXT NOT NULL,
    run_id TEXT NOT NULL,
    type TEXT NOT NULL,
    payload TEXT NOT NULL,
    summary TEXT NOT NULL,
    requires_approval INTEGER NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    decided_by TEXT, decided_at TEXT, decision_note TEXT,
    executed_at TEXT, result TEXT, error TEXT,
    approved_hash TEXT
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL, run_id TEXT NOT NULL, action_id INTEGER,
    event TEXT NOT NULL, detail TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit is append-only'); END;
CREATE TABLE IF NOT EXISTS llm_calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL, run_id TEXT NOT NULL, automation TEXT NOT NULL,
    purpose TEXT NOT NULL, model TEXT NOT NULL, mode TEXT NOT NULL,
    input_tokens INTEGER NOT NULL, output_tokens INTEGER NOT NULL,
    cost_usd REAL NOT NULL, duration_s REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS seen_items (
    automation TEXT NOT NULL, item_key TEXT NOT NULL, first_seen_at TEXT NOT NULL,
    PRIMARY KEY (automation, item_key)
);
"""

# Columns set_status() is allowed to fill in.
_EXTRA_COLUMNS = {
    "decided_by", "decided_at", "decision_note", "executed_at", "result", "error",
    "approved_hash",
}


def now() -> str:
    """Current time in UTC, as text (2026-11-14T09:30:00+00:00)."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def fingerprint(action: dict) -> str:
    """Short signature of what an action will do (type, key and payload).

    Stored when a human approves, checked again just before execution:
    if anything changed in between, the signatures differ.
    """
    content = [action["type"], action["idempotency_key"], action["payload"]]
    text = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Store:
    def __init__(self, path: Path | str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None: each statement is saved immediately.
        self.conn = sqlite3.connect(path, isolation_level=None, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    # ---- actions -----------------------------------------------------------

    @staticmethod
    def _action(row: sqlite3.Row | None) -> dict | None:
        if row is None:
            return None
        action = dict(row)
        action["payload"] = json.loads(action["payload"])
        return action

    def add_action(
        self, *, idempotency_key: str, automation: str, run_id: str, type: str,
        payload: dict, summary: str, requires_approval: bool, status: str,
    ) -> dict | None:
        """Store a new action. Returns None if this idempotency key already exists."""
        try:
            self.conn.execute(
                "INSERT INTO actions (idempotency_key, automation, run_id, type, payload,"
                " summary, requires_approval, status, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (idempotency_key, automation, run_id, type,
                 json.dumps(payload, sort_keys=True, ensure_ascii=False),
                 summary, int(requires_approval), status, now()),
            )
        except sqlite3.IntegrityError:
            return None
        return self.get_action_by_key(idempotency_key)

    def get_action(self, action_id: int) -> dict | None:
        cur = self.conn.execute("SELECT * FROM actions WHERE id = ?", (action_id,))
        return self._action(cur.fetchone())

    def get_action_by_key(self, idempotency_key: str) -> dict | None:
        cur = self.conn.execute(
            "SELECT * FROM actions WHERE idempotency_key = ?", (idempotency_key,)
        )
        return self._action(cur.fetchone())

    def list_actions(self, status: str | None = None) -> list[dict]:
        if status is None:
            cur = self.conn.execute("SELECT * FROM actions ORDER BY id")
        else:
            cur = self.conn.execute("SELECT * FROM actions WHERE status = ? ORDER BY id", (status,))
        return [self._action(row) for row in cur.fetchall()]

    def set_status(self, action_id: int, new: str, *, expected: str, **extra: str | None) -> bool:
        """Change the status only if it is still `expected`. Returns False otherwise.

        This "compare then change" in one step stops two runs from both taking
        the same action.
        """
        unknown = set(extra) - _EXTRA_COLUMNS
        if unknown:
            raise ValueError(f"unknown columns: {sorted(unknown)}")
        assignments = ", ".join(["status = ?", *(f"{column} = ?" for column in extra)])
        cur = self.conn.execute(
            f"UPDATE actions SET {assignments} WHERE id = ? AND status = ?",
            (new, *extra.values(), action_id, expected),
        )
        return cur.rowcount == 1

    # ---- audit -------------------------------------------------------------

    def add_audit(self, event: str, *, action_id: int | None = None, run_id: str = "",
                  detail: str = "") -> None:
        self.conn.execute(
            "INSERT INTO audit (ts, run_id, action_id, event, detail) VALUES (?,?,?,?,?)",
            (now(), run_id, action_id, event, detail),
        )

    def list_audit(self, action_id: int | None = None) -> list[dict]:
        if action_id is None:
            cur = self.conn.execute("SELECT * FROM audit ORDER BY id")
        else:
            cur = self.conn.execute(
                "SELECT * FROM audit WHERE action_id = ? ORDER BY id", (action_id,)
            )
        return [dict(row) for row in cur.fetchall()]

    # ---- model calls -------------------------------------------------------

    def add_llm_call(
        self, *, run_id: str, automation: str, purpose: str, model: str, mode: str,
        input_tokens: int, output_tokens: int, cost_usd: float, duration_s: float,
    ) -> None:
        self.conn.execute(
            "INSERT INTO llm_calls (ts, run_id, automation, purpose, model, mode, input_tokens,"
            " output_tokens, cost_usd, duration_s) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (now(), run_id, automation, purpose, model, mode, input_tokens, output_tokens,
             cost_usd, duration_s),
        )

    def llm_spend(self, *, run_id: str | None = None, month: str | None = None) -> float:
        """Total spent in USD for one run, or for one month given as 'YYYY-MM'."""
        if run_id is not None:
            cur = self.conn.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) FROM llm_calls WHERE run_id = ?", (run_id,)
            )
        else:
            cur = self.conn.execute(
                "SELECT COALESCE(SUM(cost_usd), 0) FROM llm_calls WHERE ts LIKE ?",
                (f"{month or now()[:7]}%",),
            )
        return float(cur.fetchone()[0])

    # ---- inputs already seen ----------------------------------------------

    def mark_seen(self, automation: str, item_key: str) -> bool:
        """Remember an input. Returns True the first time, False if already seen."""
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO seen_items (automation, item_key, first_seen_at)"
            " VALUES (?,?,?)",
            (automation, item_key, now()),
        )
        return cur.rowcount == 1
