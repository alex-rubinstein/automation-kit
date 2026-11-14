"""Replay first (spec 3.4): only a really executed `classify/<category>` label is replayed."""

import pytest

from automations.classify_emails import main
from automations.classify_emails.tests.helpers_classify_emails import (
    counting_answer,
    make_ctx,
    make_item,
)

SUPPORT = '{"category": "support"}'


def seed_label_row(ctx, status, label, item_id="msg-001"):
    """Put an `apply_label:<id>` row in the store, as an earlier run would have left it."""
    ctx.store.add_action(
        idempotency_key=f"apply_label:{item_id}", automation="classify_emails", run_id="earlier",
        type="apply_label", payload={"message_id": item_id, "label": label},
        summary="seeded", requires_approval=False, status=status,
    )


@pytest.mark.parametrize("status", ["ready", "failed", "pending"])
def test_replay_ignores_a_label_row_that_is_not_executed(tmp_path, status):
    fake, calls = counting_answer(SUPPORT)
    ctx, _ = make_ctx(tmp_path, {"classify": fake})
    seed_label_row(ctx, status, "classified/lead")

    decision = main.process_item(make_item(), ctx)

    assert decision == {"category": "support", "source": "model"}
    assert len(calls) == 1


@pytest.mark.parametrize("label", ["foo", "classified/foo", "lead", "classified/"])
def test_replay_ignores_an_executed_row_with_an_unknown_label(tmp_path, label):
    fake, calls = counting_answer(SUPPORT)
    ctx, _ = make_ctx(tmp_path, {"classify": fake})
    seed_label_row(ctx, "executed", label)

    decision = main.process_item(make_item(), ctx)

    assert decision == {"category": "support", "source": "model"}
    assert len(calls) == 1


def test_replay_uses_an_executed_row_with_a_known_label(tmp_path):
    fake, calls = counting_answer(SUPPORT)
    ctx, _ = make_ctx(tmp_path, {"classify": fake})
    seed_label_row(ctx, "executed", "classified/invoice")

    decision = main.process_item(make_item(), ctx)

    assert decision == {"category": "invoice", "source": "stored"}
    assert calls == []


def test_a_dry_run_after_a_live_executed_run_replays_the_stored_category(tmp_path):
    live_fake, live_calls = counting_answer('{"category": "lead"}')
    live_ctx, _ = make_ctx(tmp_path, {"classify": live_fake}, dry_run=False)
    main.process_item(make_item(), live_ctx)
    dry_fake, dry_calls = counting_answer(SUPPORT)
    dry_ctx, _ = make_ctx(tmp_path, {"classify": dry_fake}, dry_run=True)

    decision = main.process_item(make_item(), dry_ctx)

    assert decision == {"category": "lead", "source": "stored"}
    assert len(live_calls) == 1
    assert dry_calls == []
