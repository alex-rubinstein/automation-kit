"""Spending caps: safe worst-case estimate, price tiers, timeouts, two runs at once."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from core.errors import BudgetExceeded, LLMError
from core.llm import LLM, cost_usd, load_pricing
from core.store import Store

# 1 USD per million tokens, both ways. The worst case of ask() below is
# 1 + 1 bytes + 200 framing + 1,000 output = 1,202 tokens = 0.001202 USD.
PRICING = {"test-model": {"input": 1.0, "output": 1.0}}
WORST = 0.001202


class Stub:
    """Plays the model API. `during_call` runs while "the request is in flight"."""

    def __init__(self, error=None, during_call=None):
        self.error, self.during_call, self.calls = error, during_call, 0
        self.messages = self

    def create(self, **request):
        self.calls += 1
        if self.during_call:
            self.during_call()
        if self.error:
            raise self.error
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="ok")],
            usage=SimpleNamespace(input_tokens=1000, output_tokens=1000), stop_reason="end_turn",
        )


def make_llm(store, settings, client, run_id="run-1", pricing=PRICING, model="test-model", **caps):
    config = replace(settings, llm_mode="live", llm_model=model, **caps)
    return LLM(store, config, run_id=run_id, automation="test", client=client, pricing=pricing)


def ask(llm):
    return llm.call_model("classify", "s", "u", max_tokens=1000)


def test_proof_two_runs_at_once_cannot_both_slip_under_the_cap(settings):
    """The month cap leaves room for ONE call. A second run asks while the first is in flight."""
    second_client, outcome = Stub(), []
    second = make_llm(Store(settings.db_path), settings, second_client, "run-B",
                      llm_budget_per_month_usd=0.002)

    def other_run_asks_now():
        try:
            ask(second)
        except BudgetExceeded:
            outcome.append("refused")

    first = make_llm(Store(settings.db_path), settings, Stub(during_call=other_run_asks_now),
                     "run-A", llm_budget_per_month_usd=0.002)
    ask(first)

    assert outcome == ["refused"]
    assert second_client.calls == 0


def test_long_prompt_tier_applies_to_the_whole_request():
    pricing = load_pricing()
    haiku = pricing["claude-haiku-5-5"]

    normal = cost_usd("claude-haiku-5-5", 100_000, 1_000, pricing)
    long = cost_usd("claude-haiku-5-5", 100_001, 1_000, pricing)

    assert normal == pytest.approx((100_000 * haiku["input"] + 1_000 * haiku["output"]) / 1e6)
    expected = (100_001 * haiku["input_long"] + 1_000 * haiku["output_long"]) / 1e6
    assert long == pytest.approx(expected)
    assert haiku["input_long"] == 5 * haiku["input"]
    assert haiku["output_long"] == 5 * haiku["output"]


def test_dense_text_is_priced_at_the_long_tier_before_the_call(store, settings):
    client = Stub()
    llm = make_llm(store, settings, client, pricing=load_pricing(), model="claude-haiku-5-5",
                   llm_budget_per_run_usd=0.05)
    dense = "é" * 60_000  # 60,000 characters, 120,000 bytes: could pass 100,000 tokens

    with pytest.raises(BudgetExceeded):
        llm.call_model("classify", "system", dense, max_tokens=1000)
    assert client.calls == 0


def test_real_cost_replaces_the_reservation(store, settings):
    llm = make_llm(store, settings, Stub())

    result = ask(llm)

    row = dict(store.conn.execute("SELECT * FROM llm_calls").fetchone())
    assert (row["mode"], row["input_tokens"], row["output_tokens"]) == ("live", 1000, 1000)
    assert row["cost_usd"] == result.cost_usd == pytest.approx(0.002)


def test_a_timed_out_call_stays_counted_at_its_worst_case(store, settings):
    """We got no answer, but the provider may still bill the request."""
    llm = make_llm(store, settings, Stub(error=TimeoutError("too slow")))

    with pytest.raises(LLMError):
        ask(llm)

    assert store.llm_spend(run_id="run-1") == pytest.approx(WORST)


def test_a_reservation_left_by_a_crash_still_counts(store, settings):
    llm = make_llm(store, settings, Stub(error=KeyboardInterrupt()))

    with pytest.raises(KeyboardInterrupt):
        ask(llm)

    assert store.llm_spend(run_id="run-1") == pytest.approx(WORST)


def test_refused_call_leaves_no_reservation_behind(store, settings):
    llm = make_llm(store, settings, Stub(), llm_budget_per_run_usd=0.001)

    with pytest.raises(BudgetExceeded, match="run budget"):
        ask(llm)

    assert store.conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0] == 0
    assert store.conn.in_transaction is False
