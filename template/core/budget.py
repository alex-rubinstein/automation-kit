"""Spending caps for the AI model.

Before each real call, core/llm.py RESERVES the worst-case cost of that call in the
ledger (table llm_calls). The question "would this go over a cap?" and the reservation
happen in one database transaction, so two runs started at the same moment cannot
both slip under the cap. After the call the reservation is replaced by the real cost.

The worst case is pessimistic on purpose: one token per byte of text (no text can use
more), the full max_tokens of output, and the higher price tier when it applies.
"""

from __future__ import annotations

import logging
import sqlite3

from core.errors import BudgetExceeded, LLMError
from core.log import log_event
from core.store import Store, now

FRAMING_TOKENS = 200  # room for what the provider adds around the messages


def input_tokens_upper_bound(*texts: str) -> int:
    """A number of tokens the texts cannot exceed: one per byte, plus framing."""
    return sum(len(text.encode("utf-8")) for text in texts) + FRAMING_TOKENS


def reserve(store: Store, *, run_id: str, automation: str, purpose: str, model: str,
            worst_cost: float, run_cap: float, month_cap: float) -> int:
    """Book the worst-case cost of one call, or raise BudgetExceeded. Returns the row id."""
    conn = store.conn
    try:
        conn.execute("BEGIN IMMEDIATE")  # one writer at a time: check and book together
    except sqlite3.OperationalError as busy:
        raise LLMError("the cost ledger is busy: call not made") from busy
    try:
        budgets = (
            ("run", store.llm_spend(run_id=run_id), run_cap),
            ("month", store.llm_spend(), month_cap),
        )
        for name, spent, cap in budgets:
            if spent + worst_cost > cap:  # GUARD: budget
                log_event("llm_budget_exceeded", logging.ERROR, budget=name, spent=spent, cap=cap)
                raise BudgetExceeded(
                    f"{name} budget: {spent:.4f} USD spent or reserved, next call up to "
                    f"{worst_cost:.4f}, cap {cap:.2f}. Call not made."
                )
        cursor = conn.execute(
            "INSERT INTO llm_calls (ts, run_id, automation, purpose, model, mode, input_tokens,"
            " output_tokens, cost_usd, duration_s) VALUES (?,?,?,?,?,'reserved',0,0,?,0)",
            (now(), run_id, automation, purpose, model, worst_cost),
        )
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")
    return cursor.lastrowid


def settle(store: Store, call_id: int, *, mode: str, cost_usd: float, input_tokens: int = 0,
           output_tokens: int = 0, duration_s: float = 0.0) -> None:
    """Replace a reservation by what really happened.

    mode: "live" (real cost), "failed" (not billed: cost 0), or "timeout" (may have
    been billed although we got no answer: the worst-case cost stays counted).
    """
    store.conn.execute(
        "UPDATE llm_calls SET mode = ?, cost_usd = ?, input_tokens = ?, output_tokens = ?,"
        " duration_s = ? WHERE id = ?",
        (mode, cost_usd, input_tokens, output_tokens, duration_s, call_id),
    )
