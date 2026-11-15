"""The command line (core/__main__.py), driven on a toy automation.

Main point: no command can make something happen outside the gate.
"""

from __future__ import annotations

import inspect
from dataclasses import replace
from types import SimpleNamespace

import pytest

import core.__main__ as cli
from core.actions import Action
from core.store import Store


@pytest.fixture
def toy(monkeypatch):
    """A toy automation: labels each item (no approval) and proposes a reply (approval)."""
    done = []

    def process_item(item, ctx):
        key = item["id"]
        ctx.gate.execute(Action("apply_label", {"id": key}, f"apply_label:{key}", "Label"))
        ctx.gate.execute(Action("send_reply", {"id": key}, f"send_reply:{key}", "Reply"))
        return {"id": key}

    module = SimpleNamespace(
        ACTION_TYPES={"apply_label": False, "send_reply": True},
        handlers=lambda settings: {
            "apply_label": lambda payload: done.append("apply_label"),
            "send_reply": lambda payload: done.append("send_reply"),
        },
        process_item=process_item,
        run=lambda ctx: [process_item({"id": "m1"}, ctx)],
    )
    monkeypatch.setattr(cli, "load_automation", lambda name: module)
    return done


def test_run_is_a_dry_run_unless_live_is_asked(toy, live, capsys):
    assert cli.main(["run", "toy"], live) == 0  # settings allow live, the command does not

    assert toy == []
    assert "DRY RUN of toy" in capsys.readouterr().out


def test_live_flag_alone_is_not_enough(toy, settings, capsys):
    assert settings.dry_run is True

    cli.main(["run", "toy", "--live"], settings)

    assert toy == []
    assert "stays a dry run" in capsys.readouterr().out


def test_real_run_with_the_fake_model_is_refused_before_anything_happens(toy, live, capsys):
    real_settings = replace(live, allow_fake_model_live=False)  # what load_settings gives

    assert cli.main(["run", "toy", "--live"], real_settings) == 1
    assert cli.main(["execute", "toy"], real_settings) == 1

    assert toy == []
    out = capsys.readouterr().out
    assert "LLM_MODE=fake" in out and "DRY_RUN=false" in out


def test_live_run_executes_only_what_needs_no_approval(toy, live, capsys):
    cli.main(["run", "toy", "--live"], live)

    assert toy == ["apply_label"]
    assert "1 action(s) waiting for approval" in capsys.readouterr().out


def test_approve_then_execute_runs_the_action_once(toy, live, capsys):
    cli.main(["run", "toy", "--live"], live)
    waiting = Store(live.db_path).list_actions("pending")[0]["id"]

    assert cli.main(["approvals", "approve", str(waiting)], live) == 1  # no name given
    assert cli.main(["execute", "toy"], live) == 0
    assert toy == ["apply_label"]

    assert cli.main(["approvals", "approve", str(waiting), "--by", "Alex"], live) == 0
    cli.main(["execute", "toy"], live)
    cli.main(["execute", "toy"], live)

    assert toy == ["apply_label", "send_reply"]


def test_rejected_action_is_never_executed(toy, live):
    cli.main(["run", "toy", "--live"], live)
    waiting = Store(live.db_path).list_actions("pending")[0]["id"]

    cli.main(["approvals", "reject", str(waiting), "--by", "Alex", "--note", "no"], live)
    cli.main(["execute", "toy"], live)

    assert toy == ["apply_label"]


def test_execute_in_dry_run_executes_nothing(toy, settings, live):
    cli.main(["run", "toy", "--live"], live)
    waiting = Store(live.db_path).list_actions("pending")[0]["id"]
    cli.main(["approvals", "approve", str(waiting), "--by", "Alex"], live)

    cli.main(["execute", "toy"], settings)  # DRY_RUN is on in these settings

    assert toy == ["apply_label"]


def test_stop_blocks_run_and_execute_until_resume(toy, live, capsys):
    cli.main(["stop", "test"], live)

    assert cli.main(["run", "toy", "--live"], live) == 1
    cli.main(["execute", "toy"], live)
    assert toy == []

    assert cli.main(["resume"], live) == 0
    cli.main(["run", "toy", "--live"], live)
    assert toy == ["apply_label"]


def test_approvals_list_and_costs_print_something_useful(toy, live, capsys):
    cli.main(["run", "toy", "--live"], live)
    capsys.readouterr()

    cli.main(["approvals", "list"], live)
    cli.main(["costs"], live)

    out = capsys.readouterr().out
    assert "send_reply: Reply" in out and "TOTAL: 0.0000 USD" in out


def test_unknown_automation_and_missing_id_are_explained(live, capsys):
    assert cli.main(["run", "does_not_exist"], live) == 1
    assert cli.main(["run", "../etc"], live) == 1
    assert cli.main(["approvals", "approve"], live) == 2
    assert "Configuration problem" in capsys.readouterr().out


def test_command_line_never_calls_a_handler_itself():
    """Handlers go to build_context() and nowhere else: only the gate may call them."""
    source = inspect.getsource(cli)

    assert source.count("handlers(") == 1
    assert "module.ACTION_TYPES, module.handlers(settings), fake_responses=fake" in source
    banned = ("._registry", "handler(payload", "requests", "httpx", "smtplib", "subprocess")
    for forbidden in banned:
        assert forbidden not in source
    assert source.count(".gate.") == 1 and ".gate.execute_approved()" in source


def test_dry_run_uses_the_canned_answers_of_the_automation(monkeypatch, settings, capsys):
    def run(ctx):
        return [{"answer": ctx.llm.call_model("greet", "system", "user").text}]

    module = SimpleNamespace(
        ACTION_TYPES={}, handlers=lambda settings: {}, run=run, FAKE_RESPONSES={"greet": "hello"}
    )
    monkeypatch.setattr(cli, "load_automation", lambda name: module)

    assert cli.main(["run", "toy"], settings) == 0
    assert "1 item(s) processed" in capsys.readouterr().out
