"""Proof tests: one per guard of the gate (core/actions.py).

Each test fails if its guard is removed. tests/prove_guards.py checks this
automatically by switching the guards off one by one.

"sent" plays the role of the outside world: if something lands in it,
a real action happened.
"""

from __future__ import annotations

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


def test_proof_dry_run_executes_nothing(store, settings):
    assert settings.dry_run is True  # the default
    gate, sent = make_gate(store, settings, requires_approval=False)

    result = gate.execute(EMAIL)

    assert sent == []
    assert result.outcome is Outcome.DRY_RUN
