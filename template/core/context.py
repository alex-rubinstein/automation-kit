"""What one run of an automation works with: settings, database, gate, model.

An automation never builds these itself. It receives a Context:

    def process_item(item: dict, ctx: Context) -> dict: ...

build_context() makes one. A real run gives it the real handlers. Tests and
evals give it harmless handlers and a throwaway database.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from core.actions import Gate, Handler
from core.config import ConfigError, Settings
from core.llm import LLM
from core.store import Store

AUTOMATION_NAME = re.compile(r"^[a-z][a-z0-9_]*$")  # snake_case, like the folder name


@dataclass
class Context:
    automation: str
    run_id: str
    settings: Settings
    store: Store  # actions, approvals, audit
    gate: Gate  # the only way to act on the outside world
    llm: LLM  # the only way to call the AI model


def new_run_id(prefix: str = "run") -> str:
    """A unique name for one run, for example run-20261114T093000Z-a1b2c3."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}-{stamp}-{uuid.uuid4().hex[:6]}"


def build_context(
    automation: str, settings: Settings, action_types: dict[str, bool],
    handlers: dict[str, Handler], *, store: Store | None = None, ledger: Store | None = None,
    run_id: str | None = None, fake_responses: dict | None = None, llm_client: object | None = None,
) -> Context:
    """Assemble the gate and the model door for one run.

    action_types  the automation's ACTION_TYPES: action type -> needs human approval
    handlers      one function per action type (the real work, or a stand-in)
    store         where actions and approvals live (default: data/state.db)
    ledger        where model costs are recorded (default: the same database)
    """
    if not AUTOMATION_NAME.match(automation):
        raise ValueError(f"automation name must be snake_case, got {automation!r}")
    # The fake model only guesses: its answers must never be acted on for real.
    fake_live = settings.llm_mode == "fake" and not settings.dry_run
    if fake_live and not settings.allow_fake_model_live:  # GUARD: fake_model_live_refused
        raise ConfigError(
            "LLM_MODE=fake cannot be combined with DRY_RUN=false: a real run needs the real "
            "model. Set LLM_MODE=live, or put DRY_RUN back to true."
        )
    if set(action_types) != set(handlers):
        mismatch = sorted(set(action_types) ^ set(handlers))
        raise ValueError(f"ACTION_TYPES and handlers do not list the same action types: {mismatch}")
    store = store or Store(settings.db_path)
    run_id = run_id or new_run_id()
    gate = Gate(store, settings, run_id=run_id, automation=automation)
    for action_type, needs_approval in action_types.items():
        # Only a literal False removes the approval step. Anything else keeps it.
        gate.register(
            action_type, handlers[action_type], requires_approval=needs_approval is not False
        )
    llm = LLM(
        ledger or store, settings, run_id=run_id, automation=automation,
        client=llm_client, fake_responses=fake_responses,
    )
    return Context(automation, run_id, settings, store, gate, llm)


def recording_handlers(
    action_types: dict[str, bool], executed: list | None = None
) -> tuple[dict[str, Handler], list]:
    """Harmless handlers for tests: they only write down what would have been done.

    Returns (handlers, executed). `executed` fills with (action type, payload) pairs.
    """
    executed = [] if executed is None else executed

    def recorder(action_type: str) -> Handler:
        def handler(payload: dict) -> None:
            executed.append((action_type, payload))

        return handler

    return {action_type: recorder(action_type) for action_type in action_types}, executed
