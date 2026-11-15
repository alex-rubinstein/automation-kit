"""Purge: erase old personal data from the local database (data/state.db).

    uv run python -m core purge --older-than 90             only counts what would go
    uv run python -m core purge --older-than 90 --confirm   really erases

For actions created more than N days ago:
- previews left by dry runs (status "simulated") are deleted;
- actions that can never run again ("executed", "rejected") lose their content: the
  payload, the summary, the result, the error text and the approver's note are erased.
  The row, its key and its status stay, so the work is still known as done and is
  never proposed again.

Never touched: actions still waiting for a person (pending, approved, ready, failed,
executing). Their number is reported so someone can reject or handle them, then purge
again. The audit trail and the cost ledger stay: they hold no content.

This only changes the local database. It executes no action and calls no integration
and no model.
"""

from __future__ import annotations

import argparse
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from core.config import Settings
from core.store import Store

ERASED = "(erased by purge)"
FINISHED = "status IN ('executed', 'rejected')"  # can never run again
OPEN = "status IN ('pending', 'approved', 'ready', 'failed', 'executing')"


@dataclass(frozen=True)
class PurgeReport:
    days: int
    previews: int  # dry-run previews older than the limit (deleted)
    finished: int  # finished actions older than the limit (content erased)
    still_open: int  # old actions a person must still handle (never touched)
    erased: bool  # False: nothing was changed, this is only a count
    compacted: bool = True  # False: the file could not be rewritten (another run was active)

    def summary(self) -> str:
        verb = "Erased" if self.erased else "Would erase (add --confirm to do it)"
        lines = [
            f"{verb}, older than {self.days} day(s):",
            f"  {self.previews} dry-run preview(s) deleted",
            f"  {self.finished} finished action(s): content erased, the fact that they ran is kept",
        ]
        if self.still_open:
            lines.append(
                f"  {self.still_open} old action(s) still wait for a person and were NOT touched:"
                " reject or handle them (approvals list), then purge again"
            )
        if not self.compacted:
            lines.append("  The file could not be compacted now: run the same command again later.")
        return "\n".join(lines)


def purge(store: Store, older_than_days: int, confirm: bool = False) -> PurgeReport:
    """Count, and with confirm=True erase, the personal data older than N days."""
    if older_than_days < 0:
        raise ValueError("--older-than must be zero or more days")
    cutoff = (datetime.now(UTC) - timedelta(days=older_than_days)).isoformat(timespec="seconds")
    conn = store.conn

    def count(condition: str, *extra: str) -> int:
        query = f"SELECT COUNT(*) FROM actions WHERE created_at < ? AND {condition}"
        return conn.execute(query, (cutoff, *extra)).fetchone()[0]

    previews = count("status = 'simulated'")
    finished = count(f"{FINISHED} AND summary != ?", ERASED)
    still_open = count(OPEN)
    if not confirm:
        return PurgeReport(older_than_days, previews, finished, still_open, erased=False)

    conn.execute("PRAGMA secure_delete = ON")  # overwrite what is removed, on disk too
    conn.execute("DELETE FROM actions WHERE created_at < ? AND status = 'simulated'", (cutoff,))
    conn.execute(
        "UPDATE actions SET payload = '{}', summary = ?, result = NULL, error = NULL,"
        f" decision_note = NULL WHERE created_at < ? AND {FINISHED}",
        (ERASED, cutoff),
    )
    store.add_audit(
        "purged",
        detail=f"older than {older_than_days} days: {previews} previews deleted, "
        f"{finished} finished actions erased",
    )
    compacted = True
    try:
        conn.execute("VACUUM")  # rewrite the file so that erased text does not linger in it
    except sqlite3.OperationalError:
        compacted = False
    return PurgeReport(older_than_days, previews, finished, still_open, True, compacted)


def command(args: argparse.Namespace, settings: Settings) -> int:
    """The `purge` command of `python -m core`."""
    try:
        report = purge(Store(settings.db_path), args.older_than, confirm=args.confirm)
    except ValueError as problem:
        print(f"Not done: {problem}")
        return 2
    print(report.summary())
    return 0
