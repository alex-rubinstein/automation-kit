"""The small building blocks of the gate: what an action is, and how it can end.

Kept apart from core/actions.py so that file holds only the guards.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

# A handler does the real work for one action type (for example: send the email).
Handler = Callable[[dict], dict | None]


class UnknownActionType(Exception):
    """The action type was never registered with register()."""


class Outcome(StrEnum):
    BLOCKED = "blocked_kill_switch"
    DUPLICATE = "duplicate"
    IN_DOUBT = "in_doubt"  # a run stopped mid-action: a person must check
    PENDING = "pending_approval"
    REJECTED = "rejected"
    DRY_RUN = "dry_run"
    EXECUTED = "executed"
    FAILED = "failed"


@dataclass(frozen=True)
class Action:
    type: str  # for example "send_email"
    payload: dict  # what the handler needs (must be plain JSON data)
    idempotency_key: str  # same key in one automation = same action ("send_email:<msg id>")
    summary: str  # one line a human can read, in the client's language


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    action_id: int
    detail: str = ""

    @property
    def executed(self) -> bool:
        return self.outcome is Outcome.EXECUTED
