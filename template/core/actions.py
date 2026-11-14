"""THE gate: the only place where an automation may act on the outside world.

Automation code never sends, pays, deletes or writes anything directly.
It builds an Action and gives it to Gate.execute(). The gate then asks four
questions, always in this order, and stops at the first "no":

    1. kill switch   Is everything stopped?                    -> blocked
    2. idempotency   Was this exact action already handled?    -> duplicate
    3. approval      Does it need a human OK it does not have? -> pending
                     Is the OK still valid for this exact content? -> pending again
    4. dry run       Are we in simulation mode?                -> "would do"

Only then is the action executed, and the result is written to the audit log.

Each question is ONE line marked "# GUARD: <name>". tests/prove_guards.py
switches these lines off one by one and checks that a test fails each time.
Do not split or reword these lines without running that script.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from core import killswitch
from core.config import Settings
from core.log import log_event, redact
from core.store import Store, fingerprint, now

# A handler does the real work for one action type (for example: send the email).
Handler = Callable[[dict], dict | None]

# Statuses meaning "this action already went through": never run it again.
HANDLED = ("executed", "executing", "failed")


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
    idempotency_key: str  # same key = same action. Example: "send_email:<message id>"
    summary: str  # one line a human can read, in the client's language


@dataclass(frozen=True)
class Result:
    outcome: Outcome
    action_id: int
    detail: str = ""

    @property
    def executed(self) -> bool:
        return self.outcome is Outcome.EXECUTED


class Gate:
    def __init__(self, store: Store, settings: Settings, run_id: str = "",
                 automation: str = "") -> None:
        self.store = store
        self.settings = settings
        self.run_id = run_id
        self.automation = automation
        self._registry: dict[str, tuple[Handler, bool]] = {}

    def register(self, action_type: str, handler: Handler, requires_approval: bool = True) -> None:
        """Declare an action type. Approval is required unless explicitly switched off.

        Whether approval is needed is decided HERE, by the code, never by the
        Action itself: text coming from an email or a model cannot change it.
        """
        self._registry[action_type] = (handler, requires_approval)

    def execute(self, action: Action) -> Result:
        """Propose one action and take it as far as the four guards allow."""
        if action.type not in self._registry:
            raise UnknownActionType(action.type)
        if not action.idempotency_key.strip():
            raise ValueError("an action needs a non-empty idempotency_key")
        json.dumps(action.payload)  # fails early if the payload is not plain JSON data

        row = self.store.get_action_by_key(action.idempotency_key)
        if row is None:
            needs_approval = self._registry[action.type][1]
            row = self.store.add_action(
                idempotency_key=action.idempotency_key, automation=self.automation,
                run_id=self.run_id, type=action.type, payload=action.payload,
                summary=action.summary, requires_approval=needs_approval,
                status="pending" if needs_approval else "ready",
            )
            if row is None:  # another run stored the same key a moment ago
                row = self.store.get_action_by_key(action.idempotency_key)
            else:
                self.store.add_audit("proposed", action_id=row["id"], run_id=self.run_id)
        if row["type"] != action.type:
            raise ValueError("this idempotency_key is already used by another action type")
        # From here on we only use the STORED action: what a human approved is what runs.
        return self._process(row)

    def execute_approved(self) -> list[Result]:
        """Run the actions a human has approved (only the types registered here)."""
        approved = self.store.list_actions("approved")
        return [self._process(row) for row in approved if row["type"] in self._registry]

    def _process(self, row: dict) -> Result:
        handler, registered_approval = self._registry[row["type"]]
        status = row["status"]

        if killswitch.is_on(self.settings):  # GUARD: kill_switch
            return self._report(row, Outcome.BLOCKED, "kill switch is on")

        if status in HANDLED:  # GUARD: idempotency
            if status == "executing":
                # A run took this action and never recorded the end (crash, power cut,
                # or still running). It may or may not have happened: never guess.
                log_event("action_in_doubt", logging.ERROR, action_id=row["id"])
                return self._report(
                    row, Outcome.IN_DOUBT,
                    "a run stopped in the middle: check the outside system, then retry_failed",
                )
            outcome = Outcome.FAILED if status == "failed" else Outcome.DUPLICATE
            return self._report(row, outcome, f"already {status}: not run again")

        # Only two statuses may go further: "approved" by a human, or "ready" when
        # this type needs no approval. Anything else (pending, rejected, unknown) stops.
        needs_approval = registered_approval or bool(row["requires_approval"])
        may_run = status == "approved" or (status == "ready" and not needs_approval)
        if not may_run:  # GUARD: approval
            if status == "ready":  # the rule became stricter since it was stored
                self.store.set_status(row["id"], "pending", expected="ready")
            outcome = Outcome.REJECTED if status == "rejected" else Outcome.PENDING
            return self._report(row, outcome, "no human approval")

        problem = self._approval_problem(row) if status == "approved" else ""
        if problem:  # GUARD: approval_integrity
            self.store.set_status(row["id"], "pending", expected="approved")
            log_event("approval_invalid", logging.ERROR, action_id=row["id"], problem=problem)
            return self._report(row, Outcome.PENDING, f"approval no longer valid: {problem}")

        if self.settings.dry_run:  # GUARD: dry_run
            return self._report(row, Outcome.DRY_RUN, f"would do: {row['summary']}")

        # Take the action. If another run took it first, the status changed: stop.
        if not self.store.set_status(row["id"], "executing", expected=status):
            return self._report(row, Outcome.DUPLICATE, "taken by another run")
        try:
            output = handler(dict(row["payload"]))
        except Exception as exc:  # noqa: BLE001 - any failure must end cleanly
            error = f"{type(exc).__name__}: {exc}"[:300]
            self.store.set_status(
                row["id"], "failed", expected="executing", error=error, executed_at=now()
            )
            return self._report(row, Outcome.FAILED, error)
        self.store.set_status(
            row["id"], "executed", expected="executing",
            result=json.dumps(output, default=str), executed_at=now(),
        )
        return self._report(row, Outcome.EXECUTED)

    def _approval_problem(self, row: dict) -> str:
        """Why an approval must not be trusted any more ("" when it is fine)."""
        if row["approved_hash"] != fingerprint(row):
            return "content changed after approval"
        # An approval does not last forever: an email approved months ago during
        # tests must not leave the day someone switches dry run off.
        max_age = timedelta(hours=self.settings.approval_max_age_hours)
        try:
            age = datetime.now(UTC) - datetime.fromisoformat(row["decided_at"])
        except (TypeError, ValueError):
            return "approval date unreadable"
        if age > max_age:
            return f"approved more than {max_age.total_seconds() / 3600:g} hours ago"
        return ""

    def _report(self, row: dict, outcome: Outcome, detail: str = "") -> Result:
        """Write what happened to the audit log and the run log."""
        safe_detail = redact(detail)
        self.store.add_audit(
            outcome.value, action_id=row["id"], run_id=self.run_id, detail=safe_detail
        )
        log_event(
            "action_" + outcome.value, action_id=row["id"], type=row["type"], detail=safe_detail
        )
        return Result(outcome, row["id"], detail)
