"""Spec amendments: control characters in the draft subject (3.3, A11) and the
fake model installed only in dry run (3.6, A28)."""

import pytest

from automations.classify_emails import main
from automations.classify_emails.tests.helpers_classify_emails import (
    counting_answer,
    make_ctx,
    make_item,
    payload_of,
    rows_by_type,
    run,
    write_inbox,
)

FAKE_MODEL_WARNING = "fake model in use: decisions are not real"


@pytest.mark.parametrize(
    "subject, expected",
    [
        ("a b", "Re: a b"),
        ("a b", "Re: a b"),
        ("a\x85b", "Re: a b"),
        ("a\x0bb", "Re: a b"),
        ("a\x0cb", "Re: a b"),
        ("a\x00b", "Re: a b"),
        ("a\rb", "Re: a b"),
        ("a\nb", "Re: a b"),
        ("Hi\r\nBcc: x@y.example", "Re: Hi  Bcc: x@y.example"),
    ],
)
def test_a11_every_control_or_separator_character_becomes_a_space(tmp_path, subject, expected):
    fake, _ = counting_answer('{"category": "lead"}')

    _, _, ctx = run(tmp_path, make_item(subject=subject), {"classify": fake})

    draft = payload_of(rows_by_type(ctx)["create_draft_reply"])
    assert draft["subject"] == expected


def test_a11_a_subject_made_only_of_control_characters_gives_no_subject(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')

    _, _, ctx = run(tmp_path, make_item(subject="\x0b\x0c \x00"), {"classify": fake})

    draft = payload_of(rows_by_type(ctx)["create_draft_reply"])
    assert draft["subject"] == "Re: (no subject)"


def test_a28_live_run_without_fake_answers_skips_every_message(tmp_path, caplog):
    write_inbox(
        tmp_path,
        {
            "1.json": make_item(id="msg-1"),
            "2.json": make_item(id="msg-2", subject="Broken printer", body="It does not print."),
        },
    )
    ctx, executed = make_ctx(tmp_path, dry_run=False, llm_mode="fake")

    with caplog.at_level("WARNING"):
        decisions = main.run(ctx)

    assert decisions == []
    assert ctx.store.list_actions() == []
    assert not executed
    assert FAKE_MODEL_WARNING not in caplog.text


def test_a28_live_run_processes_rule_decided_messages_and_skips_model_ones(tmp_path, caplog):
    write_inbox(
        tmp_path,
        {
            "1.json": make_item(id="msg-1", subject="Invoice 12"),
            "2.json": make_item(id="msg-2", subject="Broken printer", body="It does not print."),
        },
    )
    ctx, executed = make_ctx(tmp_path, dry_run=False, llm_mode="fake")

    with caplog.at_level("WARNING"):
        decisions = main.run(ctx)

    rows = ctx.store.list_actions()
    assert decisions == [{"category": "invoice", "source": "rule"}]
    assert [(row["type"], row["status"]) for row in rows] == [("apply_label", "executed")]
    assert payload_of(rows[0])["message_id"] == "msg-1"
    assert len(executed) == 1
    assert FAKE_MODEL_WARNING not in caplog.text
