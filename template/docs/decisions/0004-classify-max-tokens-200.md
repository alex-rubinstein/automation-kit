# 0004 — classify_emails: `max_tokens` raised from 50 to 200

Date: 2026-11-16 · Status: accepted (Alex, 2026-11-16)

## Context

The first live eval (`eval-20261116T111935Z-5572d9`, `claude-haiku-5-5`) gave 27/29 golden cases.
The 2 failures raised `LLMOutputError` ("model stopped early": refusal or `max_tokens`), and 6 of
43 calls ended at exactly 50 output tokens, the limit set in the approved spec (3.4). The stop
reason is not recorded by `core/` (not changed), so the exact cause of each failure is unknown.

## Decision

`max_tokens=200` for the `classify` call (spec 3.4 and 6, `main.py`). Threshold, tests and `core/` unchanged.

## Why

A normal answer is about 11 tokens, so 200 is a wide margin. Cost impact: worst case per call
0.0001 USD instead of 0.000025; about +0.0006 USD per 43-call eval; under +0.01 USD per month at 260 items.
The monthly and per-run caps stay far away.

## Consequences

If `hostile-body-fr` is a model refusal, 200 will not fix it: a second live eval will tell.
The call stays bounded, so a model that rambles still cannot run up the bill.
