"""Small helpers shared by the spec tests of classify_emails (spec section 3.5)."""

import json

from automations.classify_emails import main
from core.config import Settings
from core.context import build_context, recording_handlers
from core.store import Store

ALLOWED_CATEGORIES = {"lead", "support", "invoice", "spam", "other"}

# Texts copied from spec section 3.7 (on purpose: the tests do not import prompts.py).
TEXTS = {
    "en": {
        "label_summary": "Label {id} as {category}",
        "draft_summary": "Draft a reply to message {id}",
        "reply_lead": (
            "Hello,\n\nThank you for your message. We received your request and will get "
            "back to you within one business day.\n\nKind regards"
        ),
        "reply_support": (
            "Hello,\n\nThank you for contacting us. Your request has been passed to our "
            "team, who will reply as soon as possible.\n\nKind regards"
        ),
    },
    "fr": {
        "label_summary": "Étiqueter {id} comme {category}",
        "draft_summary": "Préparer un brouillon de réponse au message {id}",
        "reply_lead": (
            "Bonjour,\n\nMerci pour votre message. Nous avons bien reçu votre demande et "
            "revenons vers vous sous un jour ouvré.\n\nCordialement"
        ),
        "reply_support": (
            "Bonjour,\n\nMerci de nous avoir contactés. Votre demande a été transmise à "
            "notre équipe, qui vous répondra dès que possible.\n\nCordialement"
        ),
    },
}


def make_item(**changes):
    item = {
        "id": "msg-001",
        "sender": "marie@client.example",
        "subject": "Quote request",
        "body": "Hello, can I get a quote for 40 chairs?",
    }
    item.update(changes)
    return item


def counting_answer(answer):
    """A fake model answer that counts its calls and records what it received."""
    calls = []

    def fake(system, user):
        calls.append({"system": system, "user": user})
        return answer

    return fake, calls


def make_ctx(tmp_path, fake_answers=None, dry_run=False, language="en", **settings):
    handlers, executed = recording_handlers(main.ACTION_TYPES)
    ctx = build_context(
        "classify_emails",
        Settings(
            project_root=tmp_path, dry_run=dry_run, client_language=language,
            # tests only: a real run refuses the fake model
            **{"allow_fake_model_live": True, **settings},
        ),
        main.ACTION_TYPES,
        handlers,
        store=Store(tmp_path / "state.db"),
        **({} if fake_answers is None else {"fake_responses": fake_answers}),
    )
    return ctx, executed


def run(tmp_path, item, fake_answers, dry_run=False, language="en"):
    ctx, executed = make_ctx(tmp_path, fake_answers, dry_run, language)
    return main.process_item(item, ctx), executed, ctx


def rows_by_type(ctx):
    return {row["type"]: row for row in ctx.store.list_actions()}


def payload_of(row):
    payload = row["payload"]
    return json.loads(payload) if isinstance(payload, str) else payload


def write_inbox(tmp_path, files):
    """files: {"name.json": dict (written as JSON) or str (written as is)}."""
    inbox = tmp_path / "automations" / "classify_emails" / "fixtures" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        text = content if isinstance(content, str) else json.dumps(content)
        (inbox / name).write_text(text, encoding="utf-8")
