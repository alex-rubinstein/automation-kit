# 0003 — The fake model is refused in a real run

Date: 2026-11-14 · Status: accepted

## Context

`LLM_MODE=fake` returns canned answers so tests and dry runs are free. With
`DRY_RUN=false`, those guesses were acted on for real (a label applied, a draft created).
An automation could guard against it by itself, but only for the cases its author thought of.

## Decision

`build_context` raises `ConfigError` naming both variables when `LLM_MODE=fake` and
`DRY_RUN=false`. Every run, command and test builds its context there, so nothing starts.
Tests that act "for real" with the fake model opt in with
`Settings(allow_fake_model_live=True)`, a field `load_settings` never reads from `.env`.

## Why

One check at the single entry point, instead of one per automation. The opt-in is
visible in the test code and cannot be switched on by configuration.

## Consequences

Going live needs three things: `DRY_RUN=false`, `LLM_MODE=live` and an API key. An
automation that never calls the model still needs `LLM_MODE=live` for a real run.
`allow_fake_model_live` outside `tests/` is a blocker for the `critic`.
