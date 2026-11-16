"""classify_emails: label every new email and prepare a draft reply (never sent) for leads
and support requests. The contract is in spec.md.

Nothing here talks to the mailbox directly except inside handlers(), behind the gate.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from automations.classify_emails import prompts
from core.actions import Action
from core.config import ConfigError
from core.errors import LLMError
from core.log import log_event
from core.prompting import wrap_untrusted
from integrations.mailbox import FakeMailbox

# Action type -> does it need a human approval? Only a literal False removes it.
ACTION_TYPES = {"apply_label": False, "create_draft_reply": True}
DRAFT_FOR = ("lead", "support")  # categories that get a draft reply
MAX_SUBJECT, MAX_BODY, MAX_DRAFT_SUBJECT = 500, 10_000, 200
# One plain address: a single "@", text on both sides, no space, control char, comma or semicolon.
SENDER = re.compile(r"[^@\s,;\x00-\x1f\x7f]+@[^@\s,;\x00-\x1f\x7f]+")
# Every control or line-separator character: none may reach the subject line of a draft.
LINE_BREAKS = re.compile(r"[\x00-\x1f\x7f\x85\u2028\u2029]")
INVOICE_WORDS = ("invoice", "facture")
SPAM_SENDERS = ("noreply", "no-reply", "newsletter", "marketing")
SPAM_WORDS = ("unsubscribe", "se désabonner")
_MAILBOXES: dict[Path, FakeMailbox] = {}


def _fake_classify(system: str, user: str) -> str:
    """Offline stand-in for the model: crude keywords, only for dry runs without credentials."""
    text = user.lower()
    if any(word in text for word in ("quote", "devis", "price", "tarif", "prix")):
        category = "lead"
    elif any(word in text for word in ("broken", "problem", "cassé", "problème", "help", "aide")):
        category = "support"
    else:
        category = "other"
    return json.dumps({"category": category})


FAKE_RESPONSES = {"classify": _fake_classify}


def get_mailbox(settings) -> FakeMailbox:
    """The mailbox of this project. Only a fake exists: see docs/recipes/new-integration.md."""
    root = Path(settings.project_root)
    if root not in _MAILBOXES:
        inbox = root / "automations" / "classify_emails" / "fixtures" / "inbox"
        _MAILBOXES[root] = FakeMailbox(inbox)
    return _MAILBOXES[root]


def _language(settings) -> str:
    language = settings.client_language
    if language not in prompts.TEXTS:
        raise ConfigError(
            "client_language is empty or not supported: set it to 'fr' or 'en' in mission.toml"
        )
    return language


def _check_item(item: object) -> None:
    if not isinstance(item, dict):
        raise ValueError("the item must be a dict")
    if not isinstance(item.get("id"), str) or not item["id"]:
        raise ValueError("'id' must be a non-empty text")
    sender = item.get("sender")
    if not isinstance(sender, str) or not SENDER.fullmatch(sender):
        raise ValueError("'sender' must be a single plain email address")
    subject, body = item.get("subject"), item.get("body")
    if not isinstance(subject, str) or not isinstance(body, str):
        raise ValueError("'subject' and 'body' must be text")
    if not subject and not body:
        raise ValueError("'subject' and 'body' are both empty")


def _stored_category(item_id: str, ctx) -> str | None:
    """The category of an earlier LIVE run (the label was really applied), if there is one."""
    row = ctx.store.get_action_by_key(ctx.automation, f"apply_label:{item_id}")
    if row is None or row["status"] != "executed":  # dry-run rows are never replayed
        return None
    label = str(row["payload"].get("label", ""))
    category = label.removeprefix("classified/")
    return category if label.startswith("classified/") and category in prompts.CATEGORIES else None


def _by_rule(sender: str, subject: str, body: str) -> str | None:
    if any(word in subject.lower() for word in INVOICE_WORDS):
        return "invoice"
    if sender.split("@")[0].lower() in SPAM_SENDERS:
        return "spam"
    if any(word in body.lower() for word in SPAM_WORDS):
        return "spam"
    return None


def _draft_subject(subject: str, language: str) -> str:
    clean = LINE_BREAKS.sub(" ", subject).strip()[:MAX_DRAFT_SUBJECT]
    return "Re: " + (clean or prompts.TEXTS[language]["no_subject"])


def process_item(item: dict, ctx) -> dict:
    """Decide the category of ONE email and propose its actions through the gate."""
    language = _language(ctx.settings)
    _check_item(item)
    texts = prompts.TEXTS[language]
    subject, body = item["subject"][:MAX_SUBJECT], item["body"][:MAX_BODY]

    category = _stored_category(item["id"], ctx)
    source = "stored"
    if category is None:
        category, source = _by_rule(item["sender"], subject, body), "rule"
    if category is None:
        source = "model"
        result = ctx.llm.call_model(
            "classify", prompts.SYSTEM.format(language=language),
            wrap_untrusted(f"Subject: {subject}\n\n{body}"),
            schema=prompts.SCHEMA, max_tokens=200,
        )
        category = result.data["category"]

    ctx.gate.execute(Action(
        "apply_label",
        {"message_id": item["id"], "label": f"classified/{category}"},
        f"apply_label:{item['id']}",
        texts["label_summary"].format(id=item["id"], category=category),
    ))
    if category in DRAFT_FOR:
        ctx.gate.execute(Action(
            "create_draft_reply",
            {"to": item["sender"], "subject": _draft_subject(subject, language),
             "body": texts[f"reply_{category}"], "reply_to_id": item["id"]},
            f"create_draft_reply:{item['id']}",
            texts["draft_summary"].format(id=item["id"]),
        ))
    return {"category": category, "source": source}


def handlers(settings) -> dict:
    """The real work, one function per action type. Only the gate calls them."""

    def apply_label(payload: dict) -> None:
        get_mailbox(settings).apply_label(payload["message_id"], payload["label"])

    def create_draft_reply(payload: dict) -> None:
        get_mailbox(settings).create_draft(
            payload["to"], payload["subject"], payload["body"], payload["reply_to_id"]
        )

    return {"apply_label": apply_label, "create_draft_reply": create_draft_reply}


def run(ctx) -> list[dict]:
    """Read the new messages, decide each one. A bad message is skipped, the others go on."""
    _language(ctx.settings)
    # The stand-in model is for dry runs only: a live run must never store its guesses.
    if ctx.settings.llm_mode == "fake" and ctx.settings.dry_run and not ctx.llm.fake_responses:
        ctx.llm.fake_responses = FAKE_RESPONSES
        log_event("fake model in use: decisions are not real", logging.WARNING)
    decisions = []
    for message in get_mailbox(ctx.settings).list_new():
        try:
            decisions.append(process_item(message, ctx))
        except (ValueError, LLMError) as problem:
            log_event(
                "item_skipped", logging.WARNING, id=str(message.get("id", "?")),
                reason=type(problem).__name__,
            )
    return decisions
