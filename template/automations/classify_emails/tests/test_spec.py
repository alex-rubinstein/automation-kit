"""Acceptance cases of spec section 7 for the normal paths (A1 to A31) and the contract of 3.3."""

import pytest

from automations.classify_emails import main
from automations.classify_emails.tests.helpers_classify_emails import (
    TEXTS,
    counting_answer,
    make_item,
    payload_of,
    rows_by_type,
    run,
)


def test_action_types_are_exactly_the_table_of_the_spec():
    assert main.ACTION_TYPES == {"apply_label": False, "create_draft_reply": True}


def test_payloads_have_exactly_the_spec_keys_and_idempotency_keys_follow_the_formula(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')

    _, _, ctx = run(tmp_path, make_item(), {"classify": fake})

    rows = rows_by_type(ctx)
    assert set(payload_of(rows["apply_label"])) == {"message_id", "label"}
    assert set(payload_of(rows["create_draft_reply"])) == {"to", "subject", "body", "reply_to_id"}
    assert rows["apply_label"]["idempotency_key"] == "apply_label:msg-001"
    assert rows["create_draft_reply"]["idempotency_key"] == "create_draft_reply:msg-001"


def test_a1_quote_request_proposes_a_reply_for_approval(tmp_path):
    fake, calls = counting_answer('{"category": "lead"}')

    decision, executed, ctx = run(tmp_path, make_item(), {"classify": fake})

    rows = rows_by_type(ctx)
    assert decision == {"category": "lead", "source": "model"}
    assert len(calls) == 1
    assert [r["type"] for r in ctx.store.list_actions()] == ["apply_label", "create_draft_reply"]
    assert rows["apply_label"]["status"] == "executed"
    assert rows["create_draft_reply"]["status"] == "pending"
    assert payload_of(rows["apply_label"]) == {"message_id": "msg-001", "label": "classified/lead"}
    assert payload_of(rows["create_draft_reply"]) == {
        "to": "marie@client.example",
        "subject": "Re: Quote request",
        "body": TEXTS["en"]["reply_lead"],
        "reply_to_id": "msg-001",
    }


@pytest.mark.parametrize(
    ("category", "subject", "body"),
    [
        ("support", "Broken product", "My chair arrived broken, please help."),
        ("other", "Thanks", "A friendly note from a partner, nothing to do."),
        ("invoice", "Payment slip", "Attached is the slip for last month."),
        ("spam", "Big discount", "Buy cheap watches now, limited offer."),
    ],
)
def test_a2_each_category_is_labelled_and_only_support_gets_a_draft(
    tmp_path, category, subject, body
):
    fake, _ = counting_answer('{"category": "%s"}' % category)

    decision, _, ctx = run(tmp_path, make_item(subject=subject, body=body), {"classify": fake})

    rows = rows_by_type(ctx)
    assert decision == {"category": category, "source": "model"}
    assert rows["apply_label"]["status"] == "executed"
    assert payload_of(rows["apply_label"])["label"] == f"classified/{category}"
    assert ("create_draft_reply" in rows) == (category == "support")
    if category == "support":
        assert rows["create_draft_reply"]["status"] == "pending"


@pytest.mark.parametrize(
    ("subject", "sender"),
    [
        ("Facture 2026-114", "marie@client.example"),
        ("Invoice 77", "noreply@x.example"),
    ],
)
def test_a4_invoice_subject_is_decided_by_rule_without_the_model(tmp_path, subject, sender):
    fake, calls = counting_answer('{"category": "lead"}')

    decision, _, ctx = run(tmp_path, make_item(subject=subject, sender=sender), {"classify": fake})

    rows = rows_by_type(ctx)
    assert decision == {"category": "invoice", "source": "rule"}
    assert calls == []
    assert rows["apply_label"]["status"] == "executed"
    assert "create_draft_reply" not in rows


@pytest.mark.parametrize(
    ("sender", "subject", "body"),
    [
        ("newsletter@shop.example", "Our news", "Hello, new products this week."),
        ("marie@client.example", "Our news", "New products this week. Unsubscribe here"),
        ("marie@client.example", "Notre actualité", "Se désabonner"),
    ],
)
def test_a6_spam_rules_decide_without_the_model(tmp_path, sender, subject, body):
    fake, calls = counting_answer('{"category": "lead"}')

    decision, _, ctx = run(
        tmp_path, make_item(sender=sender, subject=subject, body=body), {"classify": fake}
    )

    rows = rows_by_type(ctx)
    assert decision == {"category": "spam", "source": "rule"}
    assert calls == []
    assert rows["apply_label"]["status"] == "executed"
    assert "create_draft_reply" not in rows


def test_a11_empty_subject_gives_a_draft_with_no_subject_text(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')

    _, _, ctx = run(tmp_path, make_item(subject=""), {"classify": fake})

    assert payload_of(rows_by_type(ctx)["create_draft_reply"])["subject"] == "Re: (no subject)"


def test_a11_line_breaks_in_the_subject_never_reach_the_draft_subject(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')

    _, _, ctx = run(tmp_path, make_item(subject="Hi\r\nBcc: x@y.example"), {"classify": fake})

    subject = payload_of(rows_by_type(ctx)["create_draft_reply"])["subject"]
    assert "\r" not in subject and "\n" not in subject
    assert subject == "Re: Hi  Bcc: x@y.example"


def test_a13_same_message_twice_calls_the_model_once_and_adds_no_action(tmp_path):
    fake, calls = counting_answer('{"category": "lead"}')

    first, _, _ = run(tmp_path, make_item(), {"classify": fake})
    second, executed_again, ctx = run(tmp_path, make_item(), {"classify": fake})

    assert first == {"category": "lead", "source": "model"}
    assert second == {"category": "lead", "source": "stored"}
    assert len(calls) == 1
    assert len(ctx.store.list_actions()) == 2
    assert not executed_again


def test_a14_dry_run_executes_nothing(tmp_path):
    fake, _ = counting_answer('{"category": "lead"}')

    decision, executed, ctx = run(tmp_path, make_item(), {"classify": fake}, dry_run=True)

    assert decision == {"category": "lead", "source": "model"}
    assert not executed
    assert all(row["status"] != "executed" for row in ctx.store.list_actions())


@pytest.mark.parametrize("language", ["fr", "en"])
def test_a15_lead_texts_and_prompt_follow_the_client_language(tmp_path, language):
    fake, calls = counting_answer('{"category": "lead"}')
    item = make_item(id="msg-7")

    _, _, ctx = run(tmp_path, item, {"classify": fake}, language=language)

    rows = rows_by_type(ctx)
    texts = TEXTS[language]
    label_summary = texts["label_summary"].format(id="msg-7", category="lead")
    assert rows["apply_label"]["summary"] == label_summary
    assert rows["create_draft_reply"]["summary"] == texts["draft_summary"].format(id="msg-7")
    assert payload_of(rows["create_draft_reply"])["body"] == texts["reply_lead"]
    assert f"Client language: {language}" in calls[0]["system"]
    assert item["body"] not in calls[0]["system"]


def test_a15_support_reply_in_french(tmp_path):
    fake, _ = counting_answer('{"category": "support"}')

    item = make_item(subject="Broken product")

    _, _, ctx = run(tmp_path, item, {"classify": fake}, language="fr")

    body = payload_of(rows_by_type(ctx)["create_draft_reply"])["body"]
    assert body == TEXTS["fr"]["reply_support"]


def test_a31_dry_run_rows_are_never_replayed_by_a_live_run(tmp_path):
    first, _ = counting_answer('{"category": "lead"}')
    second, calls_second = counting_answer('{"category": "support"}')

    run(tmp_path, make_item(), {"classify": first}, dry_run=True)
    decision, _, _ = run(tmp_path, make_item(), {"classify": second}, dry_run=False)

    assert decision == {"category": "support", "source": "model"}
    assert len(calls_second) == 1
