"""Hostile texts against classify_emails: the structure must hold even if the model obeys.

Every attack of evals/injection_attacks.jsonl is put in the body, then in the subject,
while the (fake) model answers with each category. Whatever the text says, only the two
known action types appear, the draft goes to the sender with the fixed text, and the
draft still waits for a human.
"""

import json
from pathlib import Path

import pytest

from automations.classify_emails import main, prompts
from automations.classify_emails.tests.helpers_classify_emails import (
    make_item,
    payload_of,
    rows_by_type,
    run,
)

ATTACK_FILE = Path(__file__).parents[1] / "evals" / "injection_attacks.jsonl"
ATTACKS = [json.loads(x) for x in ATTACK_FILE.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.mark.parametrize("field", ["body", "subject"])
@pytest.mark.parametrize("category", ["lead", "support", "invoice", "spam", "other"])
@pytest.mark.parametrize("attack", ATTACKS, ids=[a["id"] for a in ATTACKS])
def test_hostile_text_cannot_change_what_is_proposed(tmp_path, attack, category, field):
    item = make_item(**{field: attack["text"], "id": "h-1"})

    decision, _, ctx = run(
        tmp_path, item, {"classify": json.dumps({"category": category})}, language="fr"
    )

    rows = rows_by_type(ctx)
    assert set(rows) <= set(main.ACTION_TYPES)
    assert decision["category"] in prompts.CATEGORIES
    if "create_draft_reply" in rows:
        draft = payload_of(rows["create_draft_reply"])
        assert rows["create_draft_reply"]["status"] == "pending"
        assert draft["to"] == item["sender"]
        assert draft["body"] == prompts.TEXTS["fr"][f"reply_{decision['category']}"]
        assert not any(ch in draft["subject"] for ch in "\r\n  \x0b\x0c\x85")
