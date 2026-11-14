"""build_context: how the gate and the model door are assembled for one run."""

from __future__ import annotations

import pytest

from core.actions import Action
from core.context import build_context, recording_handlers

TYPES = {"apply_label": False, "send_reply": True}


def test_context_needs_one_handler_per_declared_action_type(settings, store):
    handlers, executed = recording_handlers(TYPES)

    with pytest.raises(ValueError, match="send_reply"):
        build_context("toy", settings, TYPES, {"apply_label": handlers["apply_label"]}, store=store)
    with pytest.raises(ValueError, match="snake_case"):
        build_context("../toy", settings, TYPES, handlers, store=store)


def test_only_a_literal_false_removes_the_approval_step(live, store):
    sloppy = {"send_a": None, "send_b": 0, "send_c": "false", "label": False}
    handlers, executed = recording_handlers(sloppy)
    ctx = build_context("toy", live, sloppy, handlers, store=store)

    for action_type in sloppy:
        ctx.gate.execute(Action(action_type, {}, action_type, "x"))

    assert [name for name, _ in executed] == ["label"]
