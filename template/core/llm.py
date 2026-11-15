"""The single door to the AI model.

Every model call in the project goes through LLM.call_model(). It adds:
- a spending cap per run and per month: the worst-case cost of each call is reserved
  BEFORE the call (core/budget.py), so even two runs at once cannot go over
- one cost row per call in the database (table llm_calls)
- a timeout and a bounded number of retries (done by the official SDK)
- a "fake" mode with canned answers, so tests are free and work offline
- a strict check of the answer when a schema is given

Prompt-injection rules (see core/prompting.py):
- text from outside (emails, documents, web pages) is DATA. Put it in the `user`
  argument inside wrap_untrusted(), never in `system`.
- the model has no tools here. It can only return text; any action still has
  to pass the gate in core/actions.py.
"""

from __future__ import annotations

import logging
import time
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from core import budget, killswitch
from core.budget import input_tokens_upper_bound
from core.config import Settings
from core.errors import LLMError, LLMOutputError
from core.log import log_event
from core.prompting import parse_json_reply
from core.store import Store

PRICING_FILE = Path(__file__).with_name("pricing.toml")
WARN_AT = 0.8  # warn when 80 % of a budget is used


@dataclass(frozen=True)
class LLMResult:
    text: str
    data: dict | None  # the checked JSON answer when a schema was given
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    budget_warning: bool  # True when 80 % of a budget is used


def load_pricing(path: Path = PRICING_FILE) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))["models"]


def cost_usd(model: str, input_tokens: int, output_tokens: int, pricing: dict) -> float:
    if model not in pricing:
        raise LLMError(f"model {model!r} has no price in pricing.toml: call refused")
    price = pricing[model]
    long_prompt = input_tokens > price.get("long_prompt_over_tokens", float("inf"))
    rate_in = price["input_long"] if long_prompt else price["input"]
    rate_out = price["output_long"] if long_prompt else price["output"]
    return (input_tokens * rate_in + output_tokens * rate_out) / 1_000_000


class LLM:
    def __init__(
        self, store: Store, settings: Settings, run_id: str = "", automation: str = "",
        client: object | None = None,
        fake_responses: dict[str, str | Callable[[str, str], str]] | None = None,
        pricing: dict | None = None,
    ) -> None:
        self.store = store
        self.settings = settings
        self.run_id = run_id
        self.automation = automation
        self._client = client  # tests pass a stand-in here
        self.fake_responses = fake_responses or {}
        self.pricing = pricing if pricing is not None else load_pricing()

    def call_model(
        self, purpose: str, system: str, user: str, schema: dict | None = None,
        model: str | None = None, max_tokens: int = 2048,
    ) -> LLMResult:
        """Ask the model one question. `purpose` is a short name used in the cost log."""
        settings = self.settings
        model = model or settings.llm_model
        if killswitch.is_on(settings):
            raise LLMError("kill switch is on: no model call")
        if len(system) + len(user) > settings.llm_max_input_chars:
            raise LLMError(f"input larger than {settings.llm_max_input_chars} characters")
        if schema:
            keys = sorted(schema)
            system += f"\nAnswer with one JSON object only, with exactly these keys: {keys}."

        started = time.monotonic()
        if settings.llm_mode == "fake":
            text, tokens_in, tokens_out, cost = self._fake(purpose, system, user), 0, 0, 0.0
            self.store.add_llm_call(
                run_id=self.run_id, automation=self.automation, purpose=purpose, model=model,
                mode="fake", input_tokens=0, output_tokens=0, cost_usd=0.0,
                duration_s=round(time.monotonic() - started, 3),
            )
        else:
            text, tokens_in, tokens_out, cost = self._paid_call(
                purpose, model, system, user, max_tokens, started
            )
        warning = self._budget_warning()
        data = parse_json_reply(text, schema) if schema else None
        return LLMResult(text, data, model, tokens_in, tokens_out, cost, warning)

    def _budgets(self) -> list[tuple[str, float, float]]:
        """(name, spent so far, cap) for the run and for the current month."""
        return [
            ("run", self.store.llm_spend(run_id=self.run_id), self.settings.llm_budget_per_run_usd),
            ("month", self.store.llm_spend(), self.settings.llm_budget_per_month_usd),
        ]

    def _paid_call(self, purpose: str, model: str, system: str, user: str, max_tokens: int,
                   started: float) -> tuple[str, int, int, float]:
        """Reserve the worst-case cost, call the model, then record the real cost."""
        settings = self.settings
        worst = cost_usd(model, input_tokens_upper_bound(system, user), max_tokens, self.pricing)
        call_id = budget.reserve(
            self.store, run_id=self.run_id, automation=self.automation, purpose=purpose,
            model=model, worst_cost=worst, run_cap=settings.llm_budget_per_run_usd,
            month_cap=settings.llm_budget_per_month_usd,
        )
        try:
            text, tokens_in, tokens_out, stop_reason = self._live(model, system, user, max_tokens)
        except LLMError as failure:
            # A request that timed out on our side may still be billed: it stays counted.
            timed_out = "timeout" in type(failure.__cause__).__name__.lower()
            budget.settle(
                self.store, call_id, mode="timeout" if timed_out else "failed",
                cost_usd=worst if timed_out else 0.0,
            )
            raise
        cost = cost_usd(model, tokens_in, tokens_out, self.pricing)
        budget.settle(
            self.store, call_id, mode="live", cost_usd=cost, input_tokens=tokens_in,
            output_tokens=tokens_out, duration_s=round(time.monotonic() - started, 3),
        )
        if stop_reason in ("refusal", "max_tokens"):  # billed and recorded, but unusable
            raise LLMOutputError(f"model stopped early: {stop_reason}")
        return text, tokens_in, tokens_out, cost

    def _budget_warning(self) -> bool:
        warned = False
        for name, spent, cap in self._budgets():
            if cap > 0 and spent >= WARN_AT * cap:
                log_event("llm_budget_warning", logging.WARNING, budget=name, spent=spent, cap=cap)
                warned = True
        return warned

    def _fake(self, purpose: str, system: str, user: str) -> str:
        if purpose not in self.fake_responses:
            raise LLMError(f"fake mode: no canned answer for purpose {purpose!r}")
        answer = self.fake_responses[purpose]
        return answer(system, user) if callable(answer) else answer

    def _live(
        self, model: str, system: str, user: str, max_tokens: int
    ) -> tuple[str, int, int, str]:
        if self._client is None:
            if not self.settings.anthropic_api_key:
                raise LLMError("ANTHROPIC_API_KEY is not set: cannot call the model")
            import anthropic  # imported here so tests and fake mode never need it

            self._client = anthropic.Anthropic(
                api_key=self.settings.anthropic_api_key,
                timeout=self.settings.llm_timeout_s,
                max_retries=self.settings.llm_max_retries,  # retries rate limits and 5xx
            )
        try:
            response = self._client.messages.create(
                model=model, max_tokens=max_tokens, system=system,
                messages=[{"role": "user", "content": user}],
            )
        except Exception as exc:  # noqa: BLE001 - timeout, network, API error: all end cleanly
            log_event("llm_call_failed", logging.ERROR, error=type(exc).__name__)
            raise LLMError(f"model call failed: {type(exc).__name__}") from exc
        text = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
        usage = response.usage
        return text, usage.input_tokens, usage.output_tokens, response.stop_reason
