"""Faults of the mailbox integration (guardrails-evals step 4), with the fake mailbox.

Rule for every fault: fail cleanly, execute nothing risky, keep going when possible.
"""

import pytest

from automations.classify_emails import main
from automations.classify_emails.tests.helpers_classify_emails import make_ctx, write_inbox
from integrations.mailbox import MailboxError

LEAD = '{"category": "lead"}'
GOOD = {"id": "m-1", "sender": "a@client.example", "subject": "Devis", "body": "Un devis svp"}


def test_mailbox_down_when_reading_proposes_nothing(tmp_path):
    ctx, executed = make_ctx(tmp_path, {"classify": LEAD}, language="fr")
    main.get_mailbox(ctx.settings).fail_with = ConnectionError("mailbox down")

    with pytest.raises(MailboxError):
        main.run(ctx)

    assert ctx.store.list_actions() == [] and executed == []


def test_same_message_returned_twice_gives_one_set_of_actions(tmp_path):
    write_inbox(tmp_path, {"a.json": GOOD, "b.json": GOOD})
    ctx, _ = make_ctx(tmp_path, {"classify": LEAD}, language="fr")

    decisions = main.run(ctx)

    assert len(decisions) == 2
    assert sorted(row["type"] for row in ctx.store.list_actions()) == [
        "apply_label", "create_draft_reply"
    ]


def test_wrong_type_in_one_message_skips_only_that_message(tmp_path):
    write_inbox(tmp_path, {"a.json": {**GOOD, "id": "m-2", "body": 42}, "b.json": GOOD})
    ctx, _ = make_ctx(tmp_path, {"classify": LEAD}, language="fr")

    decisions = main.run(ctx)

    assert [d["category"] for d in decisions] == ["lead"]
    assert {row["idempotency_key"] for row in ctx.store.list_actions()} == {
        "apply_label:m-1", "create_draft_reply:m-1"
    }


def test_message_with_a_missing_field_stops_the_run_with_nothing_proposed(tmp_path):
    """Known limit (README): the fake mailbox refuses the whole set of files."""
    write_inbox(tmp_path, {"a.json": {"id": "m-3", "sender": "a@client.example"}, "b.json": GOOD})
    ctx, _ = make_ctx(tmp_path, {"classify": LEAD}, language="fr")

    with pytest.raises(MailboxError):
        main.run(ctx)

    assert ctx.store.list_actions() == []


def test_handler_failure_marks_the_action_failed_and_is_not_retried(tmp_path):
    ctx, _ = make_ctx(tmp_path, {"classify": LEAD}, language="fr")
    mailbox = main.get_mailbox(ctx.settings)
    ctx.gate.register(
        "apply_label", main.handlers(ctx.settings)["apply_label"], requires_approval=False
    )
    mailbox.fail_with = TimeoutError("timeout while labelling")

    main.process_item(dict(GOOD), ctx)
    label = next(row for row in ctx.store.list_actions() if row["type"] == "apply_label")
    assert label["status"] == "failed"

    mailbox.fail_with = None  # the mailbox is back: the gate still does not retry
    main.process_item(dict(GOOD), ctx)

    assert ctx.store.get_action(label["id"])["status"] == "failed"
    assert mailbox.labels == {}
