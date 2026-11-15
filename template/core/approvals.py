"""Human approval queue.

An approval is tied to the exact content of the action (see fingerprint in
core/store.py): the gate refuses to run an approved action whose content changed.

An action that needs approval waits with the status "pending" until a person
approves or rejects it. Every decision is stored with the person's name and
the time, and written to the audit log.

Rule: only a human command (the command line) may call approve(), reject() or
retry_failed(). Automation code must never call them.
"""

from __future__ import annotations

import json

from core.log import redact
from core.store import Store, fingerprint, now


class ApprovalError(Exception):
    """The decision cannot be recorded (unknown action, wrong status, no name)."""


def list_pending(store: Store) -> list[dict]:
    return store.list_actions("pending")


def digest(store: Store) -> str:
    """Readable list of what is waiting, for the person who approves."""
    pending = list_pending(store)
    if not pending:
        return "Nothing is waiting for approval."
    lines = [f"{len(pending)} action(s) waiting for approval:", ""]
    for a in pending:
        # Show the full content, not only the summary: the content is what will run.
        lines.append(f"- [{a['id']}] {a['type']}: {a['summary']}")
        lines.append(f"    content: {json.dumps(a['payload'], ensure_ascii=False)}")
    return "\n".join(lines)


def _decide(store: Store, action_id: int, by: str, *, expected: str, new: str, note: str) -> dict:
    if not by or not by.strip():
        raise ApprovalError("a decision needs the name of the person who makes it")
    action = store.get_action(action_id)
    if action is None:
        raise ApprovalError(f"action {action_id} does not exist")
    # An approval is tied to the exact content seen at this moment.
    signature = fingerprint(action) if new == "approved" else None
    changed = store.set_status(
        action_id, new, expected=expected, approved_hash=signature,
        decided_by=by.strip(), decided_at=now(), decision_note=note,
    )
    if not changed:
        raise ApprovalError(
            f"action {action_id} is '{action['status']}', expected '{expected}': nothing changed"
        )
    store.add_audit(
        new, action_id=action_id, run_id=action["run_id"], detail=redact(f"by {by.strip()}. {note}")
    )
    return store.get_action(action_id)


def approve(store: Store, action_id: int, by: str, note: str = "") -> dict:
    """A named person allows one pending action to be executed."""
    return _decide(store, action_id, by, expected="pending", new="approved", note=note)


def reject(store: Store, action_id: int, by: str, note: str = "") -> dict:
    """A named person refuses one pending action. It will never be executed."""
    return _decide(store, action_id, by, expected="pending", new="rejected", note=note)


def retry_failed(store: Store, action_id: int, by: str, note: str = "") -> dict:
    """A named person allows a failed or interrupted action to be tried once more.

    "Interrupted" means the status stayed "executing" because a run crashed in
    the middle. Failed and interrupted actions are never retried automatically:
    the outside system may have received part of the action (for example an
    email sent just before a timeout).
    Check there first.
    """
    action = store.get_action(action_id)
    interrupted = action is not None and action["status"] == "executing"
    expected = "executing" if interrupted else "failed"
    return _decide(store, action_id, by, expected=expected, new="approved", note=note)
