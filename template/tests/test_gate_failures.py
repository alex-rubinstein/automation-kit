"""Gate behaviour when things go wrong: loosened rules, changed content,
old approvals, crashes, and two automations sharing one database.

Each test here was added after a review found the bug it describes.
"""

from __future__ import annotations

import pytest

from core import approvals, killswitch
from core.actions import Action, Gate, Outcome
from core.store import Store


def action(key="k1", body="Hello", type="send_email"):
    return Action(type=type, payload={"body": body}, idempotency_key=key, summary="Send msg")


def leave_ready_action(store, live):
    """A live run stopped by the kill switch leaves its no-approval action as "ready"."""
    killswitch.stop(live)
    make_gate(store, live, requires_approval=False)[0].execute(action())
    killswitch.resume(live)


def make_gate(store, settings, requires_approval=True, handler=None, automation="test"):
    sent = []
    gate = Gate(store, settings, run_id="run-1", automation=automation)
    gate.register("send_email", handler or sent.append, requires_approval=requires_approval)
    return gate, sent



def test_rejected_action_never_executes_even_if_the_rule_is_loosened(store, settings, live):
    leave_ready_action(store, live)  # the rule was loose at that time
    strict, _ = make_gate(store, live, requires_approval=True)
    pending = strict.execute(action())  # rule tightened: now waits for a human
    approvals.reject(store, pending.action_id, by="Alex")

    loose_live, sent = make_gate(store, live, requires_approval=False)
    result = loose_live.execute(action())

    assert sent == []
    assert result.outcome is Outcome.REJECTED


def test_pending_action_created_as_ready_never_executes_without_approval(store, settings, live):
    leave_ready_action(store, live)  # the rule was loose at that time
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


def test_two_automations_can_use_the_same_key_without_mixing(store, live):
    gate_a, sent_a = make_gate(store, live, requires_approval=False, automation="classify_emails")
    gate_b, sent_b = make_gate(store, live, requires_approval=False, automation="qualify_leads")

    gate_a.execute(action(body="from A"))
    result = gate_b.execute(action(body="from B"))

    assert result.outcome is Outcome.EXECUTED
    assert (sent_a, sent_b) == ([{"body": "from A"}], [{"body": "from B"}])


def test_execute_approved_only_runs_actions_of_its_own_automation(store, live):
    gate_a, sent_a = make_gate(store, live, automation="classify_emails")
    gate_b, sent_b = make_gate(store, live, automation="qualify_leads")
    pending = gate_a.execute(action())
    approvals.approve(store, pending.action_id, by="Alex")

    assert gate_b.execute_approved() == []
    assert sent_b == []
    assert [r.outcome for r in gate_a.execute_approved()] == [Outcome.EXECUTED]


def test_a_run_with_a_stale_view_cannot_execute_what_another_run_took(live):
    """Two runs on the same database file, each with its own connection."""
    first_store, second_store = Store(live.db_path), Store(live.db_path)
    first, sent_first = make_gate(first_store, live)
    second, sent_second = make_gate(second_store, live)
    pending = first.execute(action())
    approvals.approve(first_store, pending.action_id, by="Alex")
    stale_view = second_store.get_action(pending.action_id)  # read before the other run acts

    first.execute_approved()
    late = second._process(stale_view)

    assert (len(sent_first), sent_second) == (1, [])
    assert late.outcome is Outcome.DUPLICATE
