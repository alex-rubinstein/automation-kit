"""Required variables, log level, and what really lands in the log file."""

from __future__ import annotations

import json
import logging
from dataclasses import replace

import pytest

from core.config import ConfigError, load_settings, require_env
from core.log import log_event, redact, setup_logging


def test_require_env_names_every_missing_variable():
    env = {"GMAIL_USER": "someone", "HUBSPOT_TOKEN": "  "}

    assert require_env(["GMAIL_USER"], env) == {"GMAIL_USER": "someone"}
    with pytest.raises(ConfigError, match="HUBSPOT_TOKEN, SHOPIFY_KEY"):
        require_env(["GMAIL_USER", "HUBSPOT_TOKEN", "SHOPIFY_KEY"], env)


def test_live_model_needs_an_api_key_at_start(tmp_path):
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        load_settings(tmp_path, env={"LLM_MODE": "live"})

    ready = load_settings(tmp_path, env={"LLM_MODE": "live", "ANTHROPIC_API_KEY": "test-value"})
    assert ready.llm_mode == "live"


def test_log_level_is_read_and_checked(tmp_path):
    assert load_settings(tmp_path, env={}).log_level == "INFO"
    assert load_settings(tmp_path, env={"LOG_LEVEL": "debug"}).log_level == "DEBUG"
    with pytest.raises(ConfigError, match="LOG_LEVEL"):
        load_settings(tmp_path, env={"LOG_LEVEL": "loud"})


def read_log(settings):
    files = list(settings.logs_dir.glob("run-*.jsonl"))
    assert len(files) == 1
    return [json.loads(line) for line in files[0].read_text().splitlines()]


def test_each_event_is_one_json_line_with_run_id_and_fields(settings):
    setup_logging(settings, "run-42")

    log_event("email_sorted", item_id="msg-1", category="lead")

    assert read_log(settings) == [
        {"ts": read_log(settings)[0]["ts"], "run_id": "run-42", "level": "INFO",
         "event": "email_sorted", "item_id": "msg-1", "category": "lead"}
    ]


def test_personal_data_is_masked_before_it_reaches_the_file(settings):
    setup_logging(settings, "run-42")

    log_event("reply_drafted", to="marie@client.example", note="call +33 6 12 34 56 78")

    line = read_log(settings)[0]
    assert (line["to"], line["note"]) == ("[email]", "call [phone]")


def test_log_level_filters_and_setup_twice_does_not_duplicate_lines(settings):
    quiet = replace(settings, log_level="WARNING")
    setup_logging(quiet, "run-1")
    setup_logging(quiet, "run-2")

    log_event("detail")
    log_event("problem", logging.ERROR)

    lines = read_log(quiet)
    assert [(line["event"], line["run_id"]) for line in lines] == [("problem", "run-2")]


def test_redact_masks_ibans():
    assert redact("pay to FR76 3000 6000 0112 3456 7890 189 today") == "pay to [iban] today"


GUARD_NUMBERS = [
    "LLM_BUDGET_PER_RUN_USD", "LLM_BUDGET_PER_MONTH_USD", "LLM_TIMEOUT_S", "APPROVAL_MAX_AGE_HOURS",
]


@pytest.mark.parametrize("name", GUARD_NUMBERS)
@pytest.mark.parametrize("value", ["nan", "inf", "-1"])
def test_numbers_that_would_switch_a_guard_off_are_refused(tmp_path, name, value):
    with pytest.raises(ConfigError, match=name):
        load_settings(tmp_path, env={name: value})


def test_approval_validity_is_bounded(tmp_path):
    for value in ("0", "721"):
        with pytest.raises(ConfigError, match="APPROVAL_MAX_AGE_HOURS"):
            load_settings(tmp_path, env={"APPROVAL_MAX_AGE_HOURS": value})

    one_day = load_settings(tmp_path, env={"APPROVAL_MAX_AGE_HOURS": "24"})
    assert one_day.approval_max_age_hours == 24


def test_client_language_can_come_from_the_environment(tmp_path):
    (tmp_path / "mission.toml").write_text('[mission]\nclient_language = ""\n')

    assert load_settings(tmp_path, env={"CLIENT_LANGUAGE": "FR"}).client_language == "fr"
    assert load_settings(tmp_path, env={}).client_language == ""
