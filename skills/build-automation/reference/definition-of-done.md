# Definition of done — one automation

An automation is "built" when every line below is true. Each line can be checked
with a command or by opening a file. "Built" is not "ready for production": that
is decided by the `guardrails-evals` skill, which runs after this list is green.

## Spec

- [ ] `automations/<name>/spec.md` has the status **APPROVED by … on …**.
- [ ] Sections 3 to 8 contain no "TBD" and no example row left from the template.
- [ ] Section 9 (open questions) is empty.
- [ ] The spec still matches the code: same `ACTION_TYPES`, same decision keys and
      values, same idempotency keys, same failure behaviour. If the code had to differ,
      the spec was changed first and Alex approved the change.

## Structure

- [ ] The folder has `README.md`, `spec.md`, `main.py`, `tests/`, `evals/`, `fixtures/`
      (and `prompts.py` if the model is used).
- [ ] `main.py` exposes `ACTION_TYPES`, `process_item(item, ctx)`, `handlers(settings)`
      and `run(ctx)`, as described in `core/README.md`.
- [ ] No Python file is longer than 200 lines.
- [ ] Nothing in `core/` was changed. (If a change was needed: Alex agreed, a decision
      note exists, and `uv run python tests/prove_guards.py` still proves every guard.)

## Code

- [ ] Rules first: the model is called only where a rule cannot decide.
- [ ] Every model call goes through `ctx.llm.call_model` with a schema made of closed
      lists and simple types. `grep -n "anthropic" automations/<name>` finds nothing.
- [ ] Every outside text is passed through `wrap_untrusted()` and sits in the `user`
      argument, never in `system`.
- [ ] Every side effect goes through `ctx.gate.execute(Action(...))`.
      `process_item` calls no integration.
- [ ] Each acting function of an integration is used only inside `handlers()`.
- [ ] Every idempotency key is built from the action type and `item["id"]`.
- [ ] Every action summary is one readable line, in the client's language, without
      personal data.
- [ ] Bad inputs raise `ValueError`; model problems surface as `LLMError`. No bare
      `except:` and no `except Exception` that hides an error.
- [ ] Every integration used has a fake twin, and tests use the fake.
- [ ] No new dependency, or a decision note in `docs/decisions/` explains it.

## Tests

- [ ] The tests in `automations/<name>/tests/` were written from the spec, before the
      code, by the `test-writer` agent (or, failing that, before `main.py` existed).
- [ ] There is one test per acceptance case (spec section 7) and per failure
      behaviour (spec section 4).
- [ ] They failed before the code existed and pass now, unmodified.
- [ ] `uv run pytest -q` is green for the whole project. `uv run ruff check .` is clean.

## Dry run

- [ ] `uv run python -m core run <name>` ran on fixtures with dry run on, and Alex has
      seen the list of "would do" lines.
- [ ] Nothing was executed, sent or written outside the project during the build.

## Review

- [ ] The `critic` agent reviewed the automation. Its last verdict is **ship**.
- [ ] Every blocker and major finding was fixed together with a test that fails
      without the fix. Every minor finding is fixed or listed under "Known limits" in
      the automation's `README.md`.

## Documents

- [ ] `automations/<name>/README.md` says, in plain words: what it does, what it never
      does, how to run it, which actions wait for approval, expected cost, known limits.
- [ ] `ARCHITECTURE.md` mentions the automation and the outside systems it touches.
- [ ] A decision note exists for each real choice made (model, integration, a
      no-approval action type).
- [ ] Alex received a plain-language summary from the `explainer` agent, in `owner_language`.

## Next

- [ ] Alex was told that the next step is `/guardrails-evals <name>`, and that nothing
      may run live before its report says GO.
