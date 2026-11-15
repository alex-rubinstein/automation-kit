"""purge: old personal data leaves the database, and nothing is ever executed."""

from __future__ import annotations

import ast
import inspect

import pytest

import core.__main__ as cli
from core import approvals, purge
from core.actions import Action, Gate, Outcome
from core.store import Store

ADDRESS = "marie@client.example"
LONG_AGO = "2026-01-01T00:00:00+00:00"


@pytest.fixture
def world(store, settings, live):
    """One preview, one executed action, one rejected, one still pending. All 'old'."""
    sent = []
    dry, real = Gate(store, settings, automation="demo"), Gate(store, live, automation="demo")
    for gate in (dry, real):
        gate.register("send_email", sent.append)
        gate.register("apply_label", sent.append, requires_approval=False)

    def email(key):
        return Action("send_email", {"to": ADDRESS}, key, f"Reply to {key}")

    dry.execute(email("previewed"))
    real.execute(Action("apply_label", {"to": ADDRESS}, "labelled", "Label"))
    rejected = real.execute(email("rejected"))
    approvals.reject(store, rejected.action_id, by="Alex", note=f"not for {ADDRESS}")
    real.execute(email("waiting"))
    store.conn.execute("UPDATE actions SET created_at = ?", (LONG_AGO,))
    return SimpleWorld(store, real, sent)


class SimpleWorld:
    def __init__(self, store, gate, sent):
        self.store, self.gate, self.sent = store, gate, sent

    def statuses(self):
        return sorted(row["status"] for row in self.store.list_actions())


def test_without_confirm_it_only_counts(world):
    report = purge.purge(world.store, older_than_days=30)

    assert (report.previews, report.finished, report.still_open) == (1, 2, 1)
    assert report.erased is False
    assert world.statuses() == ["executed", "pending", "rejected", "simulated"]
    assert "Would erase" in report.summary()


def test_previews_are_deleted_and_finished_actions_lose_their_content(world):
    report = purge.purge(world.store, older_than_days=30, confirm=True)

    assert report.erased is True
    assert world.statuses() == ["executed", "pending", "rejected"]
    done = world.store.get_action_by_key("demo", "labelled")
    assert (done["payload"], done["summary"]) == ({}, purge.ERASED)
    refused = world.store.get_action_by_key("demo", "rejected")
    assert (refused["payload"], refused["decision_note"]) == ({}, None)
    assert world.store.list_audit()[-1]["event"] == "purged"


def test_actions_waiting_for_a_person_are_never_touched(world):
    purge.purge(world.store, older_than_days=30, confirm=True)

    waiting = world.store.get_action_by_key("demo", "waiting")
    assert (waiting["status"], waiting["payload"]) == ("pending", {"to": ADDRESS})


def test_recent_data_is_kept(world):
    world.store.conn.execute("UPDATE actions SET created_at = datetime('now')")

    report = purge.purge(world.store, older_than_days=30, confirm=True)

    assert (report.previews, report.finished) == (0, 0)
    assert len(world.store.list_actions()) == 4


def test_purged_work_is_still_known_as_done_and_nothing_is_executed(world):
    before = list(world.sent)

    purge.purge(world.store, older_than_days=30, confirm=True)
    again = world.gate.execute(Action("apply_label", {"to": ADDRESS}, "labelled", "Label"))
    refused = world.gate.execute(Action("send_email", {"to": ADDRESS}, "rejected", "Reply"))

    assert (again.outcome, refused.outcome) == (Outcome.DUPLICATE, Outcome.REJECTED)
    assert world.sent == before


def test_erased_text_is_gone_from_the_file_itself(world, settings):
    world.store.conn.execute("DELETE FROM actions WHERE status = 'pending'")  # the kept one
    assert ADDRESS.encode() in settings.db_path.read_bytes()

    purge.purge(world.store, older_than_days=30, confirm=True)

    assert ADDRESS.encode() not in settings.db_path.read_bytes()


def test_command_line_counts_first_and_erases_only_with_confirm(world, settings, capsys):
    assert cli.main(["purge", "--older-than", "30"], settings) == 0
    assert len(Store(settings.db_path).list_actions()) == 4

    assert cli.main(["purge", "--older-than", "30", "--confirm"], settings) == 0
    assert cli.main(["purge", "--older-than", "-1", "--confirm"], settings) == 2

    out = capsys.readouterr().out
    assert "Would erase" in out and "1 dry-run preview(s) deleted" in out
    assert "still wait for a person" in out
    assert len(Store(settings.db_path).list_actions()) == 3


def test_purge_cannot_act_on_the_outside_world():
    """It imports only the settings and the database: no gate, no integration, no model."""
    imported = set()
    for node in ast.walk(ast.parse(inspect.getsource(purge))):
        if isinstance(node, ast.ImportFrom):
            imported.add(node.module)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)

    allowed = {"__future__", "argparse", "sqlite3", "dataclasses", "datetime",
               "core.config", "core.store"}
    assert imported <= allowed


def test_approval_notes_are_masked_in_the_audit_trail(store, live):
    """The audit trail cannot be erased, so personal data must not get into it."""
    gate = Gate(store, live, automation="demo")
    gate.register("send_email", lambda payload: None)
    pending = gate.execute(Action("send_email", {}, "k", "Reply"))

    approvals.reject(store, pending.action_id, by="Alex", note=f"wrong person: {ADDRESS}")

    assert ADDRESS not in store.list_audit()[-1]["detail"]
