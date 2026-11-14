"""Store, kill switch, approvals, config and log: the small building blocks."""

from __future__ import annotations

import sqlite3
from dataclasses import replace

import pytest

from core import approvals, killswitch
from core.config import ConfigError, load_settings
from core.log import redact

# ---- store -----------------------------------------------------------------


def add(store, key="k1", status="pending"):
    return store.add_action(
        idempotency_key=key, automation="test", run_id="r1", type="send_email",
        payload={"a": 1}, summary="s", requires_approval=True, status=status,
    )


def test_same_idempotency_key_is_stored_once(store):
    assert add(store)["payload"] == {"a": 1}
    assert add(store) is None
    assert len(store.list_actions()) == 1


def test_status_changes_only_from_the_expected_status(store):
    row = add(store)

    assert store.set_status(row["id"], "approved", expected="pending") is True
    assert store.set_status(row["id"], "rejected", expected="pending") is False
    assert store.get_action(row["id"])["status"] == "approved"
    with pytest.raises(ValueError):
        store.set_status(row["id"], "x", expected="approved", payload="hacked")


def test_audit_log_cannot_be_edited_or_deleted(store):
    store.add_audit("executed", action_id=1)

    with pytest.raises(sqlite3.DatabaseError):
        store.conn.execute("UPDATE audit SET event = 'nothing happened'")
    with pytest.raises(sqlite3.DatabaseError):
        store.conn.execute("DELETE FROM audit")
    assert len(store.list_audit()) == 1


def test_mark_seen_is_true_only_the_first_time(store):
    assert store.mark_seen("classify_emails", "msg-1") is True
    assert store.mark_seen("classify_emails", "msg-1") is False
    assert store.mark_seen("other", "msg-1") is True


# ---- kill switch -----------------------------------------------------------


def test_stop_file_turns_kill_switch_on_and_resume_turns_it_off(settings):
    assert killswitch.is_on(settings) is False
    killswitch.stop(settings, reason="client asked")
    assert killswitch.is_on(settings) is True
    assert killswitch.resume(settings) is True


def test_environment_kill_switch_cannot_be_resumed_from_code(settings):
    forced = replace(settings, kill_switch=True)

    assert killswitch.is_on(forced) is True
    assert killswitch.resume(forced) is False


# ---- approvals -------------------------------------------------------------


def test_decision_needs_a_name_and_a_pending_action(store):
    row = add(store)

    with pytest.raises(approvals.ApprovalError):
        approvals.approve(store, row["id"], by="  ")
    with pytest.raises(approvals.ApprovalError):
        approvals.approve(store, 999, by="Alex")
    approved = approvals.approve(store, row["id"], by="Alex")
    assert (approved["status"], approved["decided_by"]) == ("approved", "Alex")
    assert approved["decided_at"]
    with pytest.raises(approvals.ApprovalError):
        approvals.reject(store, row["id"], by="Alex")  # already decided


def test_digest_lists_what_is_waiting(store):
    assert "Nothing" in approvals.digest(store)
    add(store)
    assert "[1] send_email: s" in approvals.digest(store)


# ---- config and log --------------------------------------------------------


def test_defaults_are_the_safe_ones(tmp_path):
    settings = load_settings(tmp_path, env={})

    assert settings.dry_run is True
    assert settings.kill_switch is False
    assert settings.llm_mode == "fake"
    assert settings.approval_max_age_hours == 72


@pytest.mark.parametrize("value", ["true", "TRUE", "yes", "", "flase", "maybe"])
def test_dry_run_stays_on_unless_explicitly_false(tmp_path, value):
    assert load_settings(tmp_path, env={"DRY_RUN": value}).dry_run is True


def test_dry_run_off_and_kill_switch_on(tmp_path):
    assert load_settings(tmp_path, env={"DRY_RUN": "false"}).dry_run is False
    assert load_settings(tmp_path, env={"KILL_SWITCH": "1"}).kill_switch is True
    assert load_settings(tmp_path, env={"KILL_SWITCH": "anything"}).kill_switch is True
    assert load_settings(tmp_path, env={"KILL_SWITCH": "false"}).kill_switch is False


def test_bad_values_are_named_in_the_error(tmp_path):
    with pytest.raises(ConfigError, match="LLM_MODE"):
        load_settings(tmp_path, env={"LLM_MODE": "real"})
    with pytest.raises(ConfigError, match="LLM_BUDGET_PER_RUN_USD"):
        load_settings(tmp_path, env={"LLM_BUDGET_PER_RUN_USD": "ten"})


def test_api_key_never_appears_when_settings_are_printed(tmp_path):
    settings = load_settings(tmp_path, env={"ANTHROPIC_API_KEY": "test-key-value"})

    assert settings.anthropic_api_key == "test-key-value"
    assert "test-key-value" not in repr(settings)


def test_languages_come_from_mission_toml(tmp_path):
    (tmp_path / "mission.toml").write_text('[mission]\nclient_language = "en"\n')

    settings = load_settings(tmp_path, env={})

    assert (settings.client_language, settings.owner_language) == ("en", "fr")


def test_redact_masks_emails_and_phone_numbers():
    text = redact("Call Jean at +33 6 12 34 56 78 or jean.dupont@example.com")

    assert "jean.dupont" not in text and "12 34" not in text
    assert "[email]" in text and "[phone]" in text
