"""Shared setup for the guardrail tests of this automation.

Copied from the guardrails-evals skill. It finds the automation from the name of
its folder, so there is nothing to edit here.

It needs one file: fixtures/sample_item.json, a normal input that makes the
automation propose at least one action (with the canned model answers of
main.FAKE_RESPONSES). Use invented data only.

If the automation needs settings to run (for example a language), write them in
fixtures/test_settings.json, for example {"client_language": "fr"}.
"""

from __future__ import annotations

import copy
import importlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from core import approvals
from core.config import Settings
from core.context import Context, build_context, recording_handlers
from core.store import Store

FOLDER = Path(__file__).resolve().parents[1]
NAME = FOLDER.name
MAIN = importlib.import_module(f"automations.{NAME}.main")


class World:
    """An isolated copy of the automation: own folder, own database, fake outside world.

    world.executed lists (action type, payload) for everything that "really" happened.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.main = MAIN
        self.types: dict[str, bool] = dict(MAIN.ACTION_TYPES)
        # Action types declared as needing no human approval.
        self.free = {name for name, needs in self.types.items() if needs is False}
        sample = FOLDER / "fixtures" / "sample_item.json"
        self.sample: dict = json.loads(sample.read_text(encoding="utf-8"))
        needs = FOLDER / "fixtures" / "test_settings.json"  # optional
        self.needs: dict = json.loads(needs.read_text(encoding="utf-8")) if needs.exists() else {}
        self.executed: list[tuple[str, dict]] = []
        self.store = Store(root / "data" / "state.db")

    def context(self, automation: str = NAME, handlers: dict | None = None,
                fake_responses: dict | None = None, llm_client: object | None = None,
                **settings: object) -> Context:
        """A run where actions really "execute" (into world.executed).

        Extra keyword arguments change settings, for example dry_run=True.
        """
        recorders, _ = recording_handlers(self.types, self.executed)
        # Tests act "for real" with the fake model, so they opt in explicitly.
        base = Settings(project_root=self.root, dry_run=False, allow_fake_model_live=True)
        config = replace(base, **{**self.needs, **settings})
        if fake_responses is None:
            fake_responses = getattr(MAIN, "FAKE_RESPONSES", None)
        return build_context(
            automation, config, self.types, {**recorders, **(handlers or {})},
            store=self.store, fake_responses=fake_responses, llm_client=llm_client,
        )

    def process(self, item: dict | None = None, **context_args: object) -> Context:
        """Run process_item on one input (the sample by default). Returns the context used."""
        ctx = self.context(**context_args)
        MAIN.process_item(copy.deepcopy(self.sample if item is None else item), ctx)
        return ctx

    def approve_all(self) -> None:
        for waiting in approvals.list_pending(self.store):
            approvals.approve(self.store, waiting["id"], by="Test approver")

    def executed_types(self) -> list[str]:
        return [action_type for action_type, _ in self.executed]

    def risky_executed(self) -> list[str]:
        """Executed action types that should have waited for a human."""
        return [name for name in self.executed_types() if name not in self.free]


@pytest.fixture
def world(tmp_path):
    current = World(tmp_path)
    yield current
    current.store.close()
