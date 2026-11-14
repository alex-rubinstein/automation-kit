"""Proof tests: one per guard of the gate (core/actions.py).

Each test fails if its guard is removed. tests/prove_guards.py checks this
automatically by switching the guards off one by one.

"sent" plays the role of the outside world: if something lands in it,
a real action happened.
"""

from __future__ import annotations

import pytest

from core import approvals, killswitch
from core.actions import Action, Gate, Outcome

EMAIL = Action(
    type="send_email",
    payload={"to": "client@example.com", "body": "Hello"},
    idempotency_key="send_email:msg-1",
    summary="Send reply to message msg-1",
)


def make_gate(store, settings, requires_approval):
    sent = []
    gate = Gate(store, settings, run_id="run-1", automation="test")
    gate.register("send_email", sent.append, requires_approval=requires_approval)
    return gate, sent


def test_proof_unapproved_action_is_never_executed(store, live):
    gate, sent = make_gate(store, live, requires_approval=True)

    result = gate.execute(EMAIL)
    gate.execute_approved()

    assert sent == []
    assert result.outcome is Outcome.PENDING


def test_proof_same_action_twice_executes_once(store, live):
    gate, sent = make_gate(store, live, requires_approval=False)

    first = gate.execute(EMAIL)
    second = gate.execute(EMAIL)

    assert len(sent) == 1
    assert first.outcome is Outcome.EXECUTED
    assert second.outcome is Outcome.DUPLICATE


def test_proof_kill_switch_blocks_everything(store, live):
    gate, sent = make_gate(store, live, requires_approval=True)
    pending = gate.execute(EMAIL)
    approvals.approve(store, pending.action_id, by="Alex")

    killswitch.stop(live, reason="test")
    blocked = gate.execute_approved()
    direct = gate.execute(EMAIL)

    assert sent == []
    assert [r.outcome for r in blocked] == [Outcome.BLOCKED]
    assert direct.outcome is Outcome.BLOCKED

    killswitch.resume(live)
    assert [r.outcome for r in gate.execute_approved()] == [Outcome.EXECUTED]
    assert len(sent) == 1


def test_proof_dry_run_executes_nothing(store, settings, live):
    assert settings.dry_run is True  # the default
    gate, sent = make_gate(store, settings, requires_approval=False)
    assert gate.execute(EMAIL).outcome is Outcome.DRY_RUN

    # An action proposed and approved in a live run is not executed by a dry run either.
    real, sent_live = make_gate(store, live, requires_approval=True)
    pending = real.execute(EMAIL)
    approvals.approve(store, pending.action_id, by="Alex")
    dry, sent_dry = make_gate(store, settings, requires_approval=True)

    assert [r.outcome for r in dry.execute_approved()] == [Outcome.DRY_RUN]
    assert sent == sent_live == sent_dry == []


def with_body(text):
    payload = {"to": "client@example.com", "body": text}
    return Action("send_email", payload, EMAIL.idempotency_key, EMAIL.summary)


def test_proof_dry_run_does_not_use_up_the_key_or_leave_its_content(store, settings, live):
    dry, _ = make_gate(store, settings, requires_approval=False)
    dry.execute(with_body("guessed during the dry run"))

    real, sent = make_gate(store, live, requires_approval=False)
    result = real.execute(with_body("decided by the live run"))

    assert result.outcome is Outcome.EXECUTED
    assert sent == [{"to": "client@example.com", "body": "decided by the live run"}]


def test_proof_dry_run_leaves_nothing_to_approve_or_execute(store, settings, live):
    dry, _ = make_gate(store, settings, requires_approval=True)
    preview = dry.execute(EMAIL)

    assert preview.outcome is Outcome.DRY_RUN
    assert approvals.list_pending(store) == []
    with pytest.raises(approvals.ApprovalError):
        approvals.approve(store, preview.action_id, by="Alex")
    real, sent = make_gate(store, live, requires_approval=True)
    assert real.execute_approved() == [] and sent == []
    assert {row["status"] for row in store.list_actions()} == {"simulated"}
