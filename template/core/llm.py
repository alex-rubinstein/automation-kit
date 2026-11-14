"""The single door to the AI model.

Every model call in the project goes through LLM.call_model(). It adds:
- a spending cap per run and per month, checked BEFORE each call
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

from core import killswitch
from core.config import Settings
from core.errors import BudgetExceeded, LLMError, LLMOutputError
from core.log import log_event
from core.prompting import parse_json_reply
from core.store import Store

PRICING_FILE = Path(__file__).with_name("pricing.toml")
WARN_AT = 0.8  # warn when 80 % of a budget is used
CHARS_PER_TOKEN = 3  # cautious estimate used to price a call before making it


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
        else:
            self._check_budget(model, len(system) + len(user), max_tokens)
            text, tokens_in, tokens_out = self._live(model, system, user, max_tokens)
            cost = cost_usd(model, tokens_in, tokens_out, self.pricing)
        # The call is paid for even if the answer turns out to be unusable: record it first.
        self.store.add_llm_call(
            run_id=self.run_id, automation=self.automation, purpose=purpose, model=model,
            mode=settings.llm_mode, input_tokens=tokens_in, output_tokens=tokens_out,
            cost_usd=cost, duration_s=round(time.monotonic() - started, 3),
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

    def _check_budget(self, model: str, input_chars: int, max_tokens: int) -> None:
        # Highest plausible cost of the next call: long input estimate + full output.
        worst = cost_usd(model, input_chars // CHARS_PER_TOKEN + 1, max_tokens, self.pricing)
        for name, spent, cap in self._budgets():
            if spent + worst > cap:  # GUARD: budget
                log_event("llm_budget_exceeded", logging.ERROR, budget=name, spent=spent, cap=cap)
                raise BudgetExceeded(
                    f"{name} budget: {spent:.4f} USD spent, next call up to {worst:.4f}, "
                    f"cap {cap:.2f}. Call not made."
                )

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

    def _live(self, model: str, system: str, user: str, max_tokens: int) -> tuple[str, int, int]:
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
        if response.stop_reason in ("refusal", "max_tokens"):
            # Still billed: record the cost, then fail.
            self.store.add_llm_call(
                run_id=self.run_id, automation=self.automation, purpose="(failed)", model=model,
                mode="live", input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
                cost_usd=cost_usd(model, usage.input_tokens, usage.output_tokens, self.pricing),
                duration_s=0.0,
            )
            raise LLMOutputError(f"model stopped early: {response.stop_reason}")
        return text, usage.input_tokens, usage.output_tokens
