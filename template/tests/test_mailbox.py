"""FakeMailbox: the stand-in mailbox used by tests, evals and dry runs."""

from __future__ import annotations

import json

import pytest

from integrations.mailbox import FakeMailbox, MailboxError


def write_message(folder, message_id, **changes):
    message = {"id": message_id, "sender": "a@client.example", "subject": "Hi", "body": "Hello"}
    (folder / f"{message_id}.json").write_text(json.dumps({**message, **changes}))


def test_lists_messages_in_file_order(tmp_path):
    write_message(tmp_path, "msg-002")
    write_message(tmp_path, "msg-001", subject="First")

    messages = FakeMailbox(tmp_path).list_new()

    assert [m["id"] for m in messages] == ["msg-001", "msg-002"]
    assert messages[0]["subject"] == "First"


def test_labelled_message_is_no_longer_new_and_label_is_applied_once(tmp_path):
    write_message(tmp_path, "msg-001")
    mailbox = FakeMailbox(tmp_path)

    mailbox.apply_label("msg-001", "lead")
    mailbox.apply_label("msg-001", "lead")

    assert mailbox.labels == {"msg-001": ["lead"]}
    assert mailbox.list_new() == []


def test_draft_is_saved_not_sent(tmp_path):
    mailbox = FakeMailbox(tmp_path)

    draft_id = mailbox.create_draft("a@client.example", "Re: Hi", "Thank you", "msg-001")

    assert draft_id == "draft-1"
    assert mailbox.drafts[0]["reply_to_id"] == "msg-001"


def test_outage_and_broken_files_raise_one_clear_error(tmp_path):
    down = FakeMailbox(tmp_path, fail_with=ConnectionError("no network"))
    with pytest.raises(MailboxError):
        down.list_new()
    with pytest.raises(MailboxError):
        down.apply_label("msg-001", "lead")

    (tmp_path / "bad.json").write_text("not json")
    with pytest.raises(MailboxError, match="bad.json"):
        FakeMailbox(tmp_path).list_new()
    (tmp_path / "bad.json").write_text('{"id": "x"}')
    with pytest.raises(MailboxError, match="sender"):
        FakeMailbox(tmp_path).list_new()
    write_message(tmp_path, "bad", id=["not", "text"])
    with pytest.raises(MailboxError, match="'id' must be"):
        FakeMailbox(tmp_path).list_new()
