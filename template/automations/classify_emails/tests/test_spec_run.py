"""run(ctx), handlers and the mailbox (spec 3.6; acceptance cases A25 to A29)."""

import pytest

from automations.classify_emails import main
from automations.classify_emails.tests.helpers_classify_emails import (
    ALLOWED_CATEGORIES,
    counting_answer,
    make_ctx,
    make_item,
    write_inbox,
)
from core.config import Settings


def test_a25_run_skips_the_bad_message_and_keeps_the_others(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')
    write_inbox(
        tmp_path,
        {
            "1.json": make_item(id="msg-1"),
            "2.json": make_item(id="msg-2", subject="Invoice 12"),
            "3.json": make_item(id="msg-3", sender=""),
        },
    )
    ctx, _ = make_ctx(tmp_path, {"classify": fake})

    decisions = main.run(ctx)

    types = sorted(row["type"] for row in ctx.store.list_actions())
    assert decisions == [
        {"category": "lead", "source": "model"},
        {"category": "invoice", "source": "rule"},
    ]
    assert types == ["apply_label", "apply_label", "create_draft_reply"]


def test_a27_run_lets_a_mailbox_error_through_with_no_action(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')
    write_inbox(tmp_path, {"1.json": make_item(), "2.json": "{this is not json"})
    ctx, _ = make_ctx(tmp_path, {"classify": fake})

    with pytest.raises(Exception) as error:
        main.run(ctx)

    assert type(error.value).__name__ == "MailboxError"
    assert ctx.store.list_actions() == []


def test_a28_fake_model_without_answers_uses_the_built_in_answers_and_warns(tmp_path, caplog):
    write_inbox(tmp_path, {"1.json": make_item()})
    ctx, executed = make_ctx(tmp_path, dry_run=True, llm_mode="fake")

    with caplog.at_level("WARNING"):
        decisions = main.run(ctx)

    rows = ctx.store.list_actions()
    assert len(decisions) == 1
    assert decisions[0]["category"] in ALLOWED_CATEGORIES
    assert rows
    assert all(row["status"] != "executed" for row in rows)
    assert not executed
    assert "fake model in use: decisions are not real" in caplog.text


def test_a29_handlers_have_the_action_type_keys_and_reach_the_mailbox(tmp_path):
    write_inbox(tmp_path, {"1.json": make_item(id="msg-1")})
    settings = Settings(
        project_root=tmp_path, dry_run=False, client_language="en", allow_fake_model_live=True
    )

    handlers = main.handlers(settings)
    mailbox = main.get_mailbox(settings)
    handlers["apply_label"]({"message_id": "msg-1", "label": "classified/lead"})
    drafts_before = len(mailbox.drafts)
    handlers["create_draft_reply"](
        {"to": "marie@client.example", "subject": "Re: Hi", "body": "Hello", "reply_to_id": "msg-1"}
    )

    assert set(handlers) == set(main.ACTION_TYPES)
    assert "classified/lead" in str(mailbox.labels)
    assert len(mailbox.drafts) == drafts_before + 1


def test_get_mailbox_returns_the_same_instance_on_every_call(tmp_path):
    write_inbox(tmp_path, {"1.json": make_item()})
    settings = Settings(
        project_root=tmp_path, dry_run=False, client_language="en", allow_fake_model_live=True
    )

    assert main.get_mailbox(settings) is main.get_mailbox(settings)
