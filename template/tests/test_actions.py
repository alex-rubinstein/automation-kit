"""Behaviour of the gate beyond the four proof tests."""

from __future__ import annotations

import pytest

from core import approvals
from core.actions import Action, Gate, Outcome, UnknownActionType


def action(key="k1", body="Hello", type="send_email"):
    return Action(type=type, payload={"body": body}, idempotency_key=key, summary="Send msg")


def make_gate(store, settings, requires_approval=True, handler=None):
    sent = []
    gate = Gate(store, settings, run_id="run-1", automation="test")
    gate.register("send_email", handler or sent.append, requires_approval=requires_approval)
    return gate, sent


def test_approval_is_required_by_default(store, live):
    sent = []
    gate = Gate(store, live)
    gate.register("send_email", sent.append)  # no requires_approval given

    assert gate.execute(action()).outcome is Outcome.PENDING
    assert sent == []


def test_approved_action_executes_once(store, live):
    gate, sent = make_gate(store, live)
    pending = gate.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")

    assert [r.outcome for r in gate.execute_approved()] == [Outcome.EXECUTED]
    assert gate.execute_approved() == []
    assert gate.execute(action()).outcome is Outcome.DUPLICATE
    assert sent == [{"body": "Hello"}]


def test_rejected_action_is_never_executed(store, live):
    gate, sent = make_gate(store, live)
    pending = gate.execute(action())
    approvals.reject(store, pending.action_id, by="Alex", note="wrong recipient")

    assert gate.execute(action()).outcome is Outcome.REJECTED
    assert gate.execute_approved() == []
    assert sent == []


def test_what_was_approved_is_what_runs(store, live):
    """Re-submitting the same key with other content cannot change an approved action."""
    gate, sent = make_gate(store, live)
    pending = gate.execute(action(body="Approved text"))
    approvals.approve(store, pending.action_id, by="Alex")

    gate.execute(action(body="Text swapped after approval"))

    assert sent == [{"body": "Approved text"}]


def test_dry_run_still_asks_for_approval_and_executes_nothing(store, settings):
    gate, sent = make_gate(store, settings)
    pending = gate.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")

    assert pending.outcome is Outcome.PENDING
    assert [r.outcome for r in gate.execute_approved()] == [Outcome.DRY_RUN]
    assert sent == []


def test_dry_run_then_live_executes(store, settings, live):
    dry_gate, _ = make_gate(store, settings, requires_approval=False)
    assert dry_gate.execute(action()).outcome is Outcome.DRY_RUN

    live_gate, sent = make_gate(store, live, requires_approval=False)
    assert live_gate.execute(action()).outcome is Outcome.EXECUTED
    assert len(sent) == 1


def test_handler_failure_ends_cleanly_and_is_not_retried(store, live):
    calls = []

    def broken(payload):
        calls.append(payload)
        raise TimeoutError("API did not answer")

    gate, _ = make_gate(store, live, requires_approval=False, handler=broken)

    first = gate.execute(action())  # must not raise
    second = gate.execute(action())

    assert first.outcome is Outcome.FAILED
    assert "TimeoutError" in first.detail
    assert second.outcome is Outcome.FAILED
    assert len(calls) == 1
    assert store.get_action(first.action_id)["status"] == "failed"


def test_failed_action_can_be_retried_only_by_a_person(store, live):
    attempts = []

    def flaky(payload):
        attempts.append(payload)
        if len(attempts) == 1:
            raise ConnectionError("down")

    gate, _ = make_gate(store, live, requires_approval=False, handler=flaky)
    failed = gate.execute(action())

    approvals.retry_failed(store, failed.action_id, by="Alex")

    assert [r.outcome for r in gate.execute_approved()] == [Outcome.EXECUTED]
    assert len(attempts) == 2


def test_unknown_action_type_is_refused(store, live):
    gate, sent = make_gate(store, live)

    with pytest.raises(UnknownActionType):
        gate.execute(action(type="delete_everything"))
    assert store.list_actions() == []


def test_empty_key_and_reused_key_are_refused(store, live):
    gate, _ = make_gate(store, live)
    gate.register("apply_label", lambda payload: None, requires_approval=False)

    with pytest.raises(ValueError):
        gate.execute(action(key="  "))
    gate.execute(action(key="shared"))
    with pytest.raises(ValueError):
        gate.execute(action(key="shared", type="apply_label"))


def test_stricter_rule_later_moves_ready_action_to_pending(store, settings, live):
    loose, _ = make_gate(store, settings, requires_approval=False)
    loose.execute(action())  # stored as "ready" during a dry run

    strict, sent = make_gate(store, live, requires_approval=True)
    result = strict.execute(action())

    assert result.outcome is Outcome.PENDING
    assert store.get_action(result.action_id)["status"] == "pending"
    assert sent == []


def test_execute_approved_ignores_types_of_other_automations(store, live):
    gate, _ = make_gate(store, live)
    pending = gate.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")

    other = Gate(store, live)
    other.register("apply_label", lambda payload: None)

    assert other.execute_approved() == []


def test_audit_trail_tells_the_story_without_personal_data(store, live):
    gate, _ = make_gate(store, live)
    secret = Action("send_email", {"to": "jean@example.com"}, "k9", "Reply to jean@example.com")
    pending = gate.execute(secret)
    approvals.approve(store, pending.action_id, by="Alex")
    gate.execute_approved()

    trail = store.list_audit(pending.action_id)

    assert [e["event"] for e in trail] == ["proposed", "pending_approval", "approved", "executed"]
    assert "by Alex" in trail[2]["detail"]
    assert all("jean@example.com" not in e["detail"] for e in trail)


# ---- review fixes ----------------------------------------------------------


def test_rejected_action_never_executes_even_if_the_rule_is_loosened(store, settings, live):
    loose, _ = make_gate(store, settings, requires_approval=False)
    loose.execute(action())  # stored as "ready" (rule was loose at that time)
    strict, _ = make_gate(store, live, requires_approval=True)
    pending = strict.execute(action())  # rule tightened: now waits for a human
    approvals.reject(store, pending.action_id, by="Alex")

    loose_live, sent = make_gate(store, live, requires_approval=False)
    result = loose_live.execute(action())

    assert sent == []
    assert result.outcome is Outcome.REJECTED


def test_pending_action_created_as_ready_never_executes_without_approval(store, settings, live):
    loose, _ = make_gate(store, settings, requires_approval=False)
    loose.execute(action())  # stored as "ready"
    strict, _ = make_gate(store, live, requires_approval=True)
    strict.execute(action())  # moved to "pending"

    loose_live, sent = make_gate(store, live, requires_approval=False)
    result = loose_live.execute(action())

    assert sent == []
    assert result.outcome is Outcome.PENDING


def test_approved_action_whose_content_changed_is_not_executed(store, live):
    gate, sent = make_gate(store, live)
    pending = gate.execute(action(body="Approved text"))
    approvals.approve(store, pending.action_id, by="Alex")
    store.conn.execute("UPDATE actions SET payload = ?", ('{"body": "Swapped in the database"}',))

    results = gate.execute_approved()

    assert sent == []
    assert [r.outcome for r in results] == [Outcome.PENDING]
    assert store.get_action(pending.action_id)["status"] == "pending"  # a human must look again


def test_approver_sees_the_full_content_not_only_the_summary(store, live):
    gate, _ = make_gate(store, live)
    gate.execute(Action("send_email", {"to": "someone@else.example"}, "k1", "Reply to msg-42"))

    assert "someone@else.example" in approvals.digest(store)


def test_old_approval_expires_and_must_be_given_again(store, live):
    gate, sent = make_gate(store, live)
    pending = gate.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")
    store.conn.execute("UPDATE actions SET decided_at = '2026-01-01T00:00:00+00:00'")

    results = gate.execute_approved()

    assert sent == []
    assert [r.outcome for r in results] == [Outcome.PENDING]
    assert "hours ago" in results[0].detail

    approvals.approve(store, pending.action_id, by="Alex")  # a fresh approval works
    assert [r.outcome for r in gate.execute_approved()] == [Outcome.EXECUTED]


def test_approval_with_unreadable_date_is_not_trusted(store, live):
    gate, sent = make_gate(store, live)
    pending = gate.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")
    store.conn.execute("UPDATE actions SET decided_at = NULL")

    assert [r.outcome for r in gate.execute_approved()] == [Outcome.PENDING]
    assert sent == []


def test_crash_in_the_middle_is_reported_as_in_doubt_and_never_rerun(store, live):
    calls = []

    def crashes(payload):
        calls.append(payload)
        raise KeyboardInterrupt  # the process is killed while the action is running

    gate, _ = make_gate(store, live, requires_approval=False, handler=crashes)
    with pytest.raises(KeyboardInterrupt):
        gate.execute(action())

    after_restart, sent = make_gate(store, live, requires_approval=False)
    result = after_restart.execute(action())

    assert result.outcome is Outcome.IN_DOUBT
    assert (len(calls), sent) == (1, [])

    approvals.retry_failed(store, result.action_id, by="Alex", note="checked: not sent")
    assert [r.outcome for r in after_restart.execute_approved()] == [Outcome.EXECUTED]
    assert len(sent) == 1
