"""build_context: how the gate and the model door are assembled for one run."""

from __future__ import annotations

from dataclasses import replace

import pytest

from core.actions import Action
from core.config import ConfigError, load_settings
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


def test_proof_fake_model_is_refused_in_a_real_run(settings, store):
    handlers, _ = recording_handlers(TYPES)
    real_run = replace(settings, dry_run=False)  # LLM_MODE is "fake" by default

    with pytest.raises(ConfigError, match="LLM_MODE=fake.*DRY_RUN=false"):
        build_context("toy", real_run, TYPES, handlers, store=store)


def test_fake_model_stays_allowed_in_dry_run_and_when_a_test_opts_in(settings, store):
    handlers, _ = recording_handlers(TYPES)

    build_context("toy", settings, TYPES, handlers, store=store)  # dry run
    opted_in = replace(settings, dry_run=False, allow_fake_model_live=True)
    build_context("toy", opted_in, TYPES, handlers, store=store)
    real_model = replace(settings, dry_run=False, llm_mode="live")
    build_context("toy", real_model, TYPES, handlers, store=store)


def test_the_opt_in_cannot_come_from_the_environment(tmp_path):
    env = {"ALLOW_FAKE_MODEL_LIVE": "true", "DRY_RUN": "false"}

    assert load_settings(tmp_path, env=env).allow_fake_model_live is False
