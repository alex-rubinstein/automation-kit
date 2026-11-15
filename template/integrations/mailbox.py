"""Mailbox: read incoming messages, label them, prepare draft replies.

Two parts, as for every integration:
- Mailbox      the list of functions an automation may rely on
- FakeMailbox  a stand-in that reads messages from JSON files and remembers what
               was asked of it. Tests, evals and dry runs use it: no network, no account.

A real mailbox (Gmail, Outlook, IMAP) is added as another class with the same three
functions; see docs/recipes/new-integration.md.

A message is a dict: {"id", "sender", "subject", "body", "received_at"}.
"sender", "subject" and "body" come from outside: treat them as untrusted text.

Reminder: list_new() only reads. apply_label() and create_draft() ACT on the
mailbox, so an automation uses them only inside handlers(), behind the gate.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

REQUIRED_FIELDS = ("id", "sender", "subject", "body")


class MailboxError(Exception):
    """The mailbox could not be read or changed."""


class Mailbox(Protocol):
    def list_new(self) -> list[dict]:
        """Messages not handled yet, oldest first."""

    def apply_label(self, message_id: str, label: str) -> None:
        """Put a label on a message (reversible, visible only inside the mailbox)."""

    def create_draft(self, to: str, subject: str, body: str, reply_to_id: str = "") -> str:
        """Save a draft (it is NOT sent). Returns the id of the draft."""


class FakeMailbox:
    """A mailbox made of JSON files, one message per file, in one folder."""

    def __init__(self, folder: Path | str, fail_with: Exception | None = None) -> None:
        self.folder = Path(folder)
        self.fail_with = fail_with  # set it to simulate an outage in tests
        self.labels: dict[str, list[str]] = {}  # message id -> labels applied
        self.drafts: list[dict] = []

    def _check_available(self) -> None:
        if self.fail_with is not None:
            raise MailboxError("mailbox unavailable") from self.fail_with

    def list_new(self) -> list[dict]:
        self._check_available()
        messages = []
        for path in sorted(self.folder.glob("*.json")):
            try:
                message = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                raise MailboxError(f"{path.name} is not valid JSON") from None
            missing = [field for field in REQUIRED_FIELDS if field not in message]
            if missing:
                raise MailboxError(f"{path.name} has no {missing}")
            if not isinstance(message["id"], str) or not message["id"]:
                raise MailboxError(f"{path.name}: 'id' must be a non-empty text")
            if message["id"] not in self.labels:  # a labelled message is no longer "new"
                messages.append(message)
        return messages

    def apply_label(self, message_id: str, label: str) -> None:
        self._check_available()
        applied = self.labels.setdefault(message_id, [])
        if label not in applied:
            applied.append(label)

    def create_draft(self, to: str, subject: str, body: str, reply_to_id: str = "") -> str:
        self._check_available()
        draft_id = f"draft-{len(self.drafts) + 1}"
        self.drafts.append(
            {"id": draft_id, "to": to, "subject": subject, "body": body, "reply_to_id": reply_to_id}
        )
        return draft_id
