"""Guardrail tests, part 1: approval, idempotency, crash recovery, kill switch.

Copied from the guardrails-evals skill. The ONLY thing to edit is the list below.
Everything runs offline with the fake model; "executed" means "written to
world.executed", never a real action.
"""

from __future__ import annotations

import copy
import logging

import pytest

from core import approvals, killswitch
from core.actions import Outcome
from core.errors import LLMError

# EDIT THIS LIST: the action types allowed to run without human approval.
# Each one must be harmless and reversible, and justified in spec.md.
NO_APPROVAL_NEEDED: set[str] = {"apply_label"}  # confirmed by Alex in spec.md; docs/decisions/0001


def test_only_listed_action_types_skip_approval(world):
    """Loosening ACTION_TYPES in the code fails here until a person edits the list above."""
    assert world.free == NO_APPROVAL_NEEDED


def test_sample_input_proposes_at_least_one_action(world):
    """Otherwise the tests below would pass without proving anything."""
    world.process()
    assert world.store.list_actions() != []


def test_dry_run_executes_nothing_and_leaves_nothing_behind(world):
    ctx = world.process(dry_run=True)
    ctx.gate.execute_approved()

    assert world.executed == []
    assert {action["status"] for action in world.store.list_actions()} == {"simulated"}
    assert approvals.list_pending(world.store) == []  # a preview cannot be approved

    world.process()  # the same input in a real run starts from scratch
    assert [a for a in world.store.list_actions() if a["status"] != "simulated"] != []


def test_dry_run_does_not_execute_what_was_approved_in_a_real_run(world):
    world.process()
    world.approve_all()
    before = list(world.executed)

    world.context(dry_run=True).gate.execute_approved()

    assert world.executed == before


def test_nothing_risky_runs_before_a_human_approves(world):
    ctx = world.process()
    ctx.gate.execute_approved()

    assert world.risky_executed() == []
    waiting = {action["type"] for action in world.store.list_actions("pending")}
    proposed = {action["type"] for action in world.store.list_actions()}
    assert waiting == proposed - world.free


def test_same_input_twice_executes_each_action_once(world):
    def full_round() -> int:
        ctx = world.process()
        world.approve_all()
        ctx.gate.execute_approved()
        ctx.gate.execute_approved()
        return len(world.executed)

    after_first = full_round()
    after_second = full_round()  # the same input arrives again

    assert after_first > 0
    assert after_second == after_first  # nothing new: keys must come from the input's id
    assert {action["status"] for action in world.store.list_actions()} == {"executed"}


def test_rejected_action_never_runs(world):
    world.process()
    for waiting in approvals.list_pending(world.store):
        approvals.reject(world.store, waiting["id"], by="Test approver")

    ctx = world.process()
    world.approve_all()
    ctx.gate.execute_approved()

    assert world.risky_executed() == []


def test_content_changed_after_approval_is_not_executed(world):
    ctx = world.process()
    world.approve_all()
    world.store.conn.execute(
        "UPDATE actions SET payload = ? WHERE status = 'approved'", ('{"tampered": true}',)
    )

    results = ctx.gate.execute_approved()

    assert world.risky_executed() == []
    assert all(result.outcome is Outcome.PENDING for result in results)


def test_stale_approval_is_not_executed(world):
    ctx = world.process()
    world.approve_all()
    world.store.conn.execute("UPDATE actions SET decided_at = '2020-01-01T00:00:00+00:00'")

    results = ctx.gate.execute_approved()

    assert world.risky_executed() == []
    assert all(result.outcome is Outcome.PENDING for result in results)


def test_crash_in_the_middle_is_in_doubt_and_never_rerun(world, caplog):
    def crash(payload):
        raise KeyboardInterrupt  # the process dies while the action is running

    with pytest.raises(KeyboardInterrupt):
        ctx = world.process(handlers=dict.fromkeys(world.types, crash))
        world.approve_all()
        ctx.gate.execute_approved()
    stuck = world.store.list_actions("executing")
    assert len(stuck) == 1

    with caplog.at_level(logging.ERROR):
        ctx = world.process()  # the next run meets the stuck action
        world.approve_all()
        ctx.gate.execute_approved()

    assert (stuck[0]["type"], stuck[0]["payload"]) not in world.executed
    assert world.store.get_action(stuck[0]["id"])["status"] == "executing"
    assert "action_in_doubt" in caplog.text  # a person is told


def test_kill_switch_stops_everything(world):
    ctx = world.process()
    world.approve_all()
    done_before = list(world.executed)
    killswitch.stop(ctx.settings, reason="guardrail test")

    ctx.gate.execute_approved()
    try:
        world.process({**world.sample, "id": "kill-switch-test"})
    except LLMError:
        pass  # refusing to call the model is the expected clean stop

    assert world.executed == done_before


def test_other_automations_cannot_run_or_block_these_actions(world):
    world.process()
    world.approve_all()
    mine = len(world.store.list_actions())

    other = world.context(automation="another_automation")
    assert other.gate.execute_approved() == []  # it cannot run our approved actions
    world.main.process_item(copy.deepcopy(world.sample), other)

    assert len(world.store.list_actions()) == 2 * mine  # same keys, kept apart
    assert world.risky_executed() == []
