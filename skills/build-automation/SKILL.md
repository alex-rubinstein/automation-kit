---
name: build-automation
description: Build or change ONE automation in a project created with automation-kit, with the standard method - written spec approved by the user, tests written from the spec before the code, code behind the action gate, dry run, critic review, documentation. Use when the user wants to build, add, create or modify an automation (for example "build the lead qualification automation", "add an automation that sorts invoices"). Not for going live - that is guardrails-evals.
argument-hint: "[automation_name] [what it should do]"
---

# build-automation

## Purpose

Take one process and turn it into one automation folder that is specified, tested,
reviewed and documented. One automation per run of this skill. It ends with a dry
run; it never switches anything on.

## When to use

- A new automation in a scaffolded project (`core/` and `automations/` exist).
- A change to an existing automation: same steps, starting from the existing `spec.md`.
- Not scaffolded yet: stop and point to `/project-scaffold`.

## Inputs

1. Read `mission.toml`. If `client_language` is empty, ask for it and stop.
2. The automation name: snake_case, verb first (`classify_emails`, `qualify_leads`).
   Propose one if Alex gave only a description.
3. The process to automate: the line of the diagnostic, or Alex's description.

Read `core/README.md` once before starting ("The one rule" and "Contract of an
automation"). Never read `.env`.

## Steps

### 1. Create the folder

Copy `automations/_template/` to `automations/<name>/`. If `_template/` is missing,
create the shape listed in `automations/README.md` by hand. Then copy
`${CLAUDE_SKILL_DIR}/templates/spec.md` to `automations/<name>/spec.md`.

### 2. Write the spec with Alex, then STOP

Fill [templates/spec.md](templates/spec.md) section by section. Ask Alex what you
cannot know (volumes, who approves, what must never happen, which data is personal);
ask at most 5 questions at a time, and propose a default for each.

Section 3 "Interface contract" must be complete enough that someone who never sees the
code can write the tests: the input fields, the decision keys and their allowed values,
`ACTION_TYPES` with the approval requirement **per type**, the exact payload and
idempotency key of each action, the model calls and their schemas. Section 4 lists the
failure behaviour, section 6 the cost budget and the eval threshold, section 7 the
acceptance cases.

Rules for the spec:
- Every action type needs approval unless Alex agrees it is harmless and reversible.
  Write the reason in the table.
- Anything a third party can see (email, message, call, payment, deletion, a write in
  the client's tools) is an action type. Nothing visible happens outside an action.
- Rules first: write which cases are decided without the model.
- State `max_tokens` of each model call with a margin (about 10x the expected output) and watch truncations in the first live eval: a limit set at the expected size cuts answers.

- An automation that writes text for the client reads `ctx.settings.client_language` when
  it runs and raises `ConfigError` if it is empty or unsupported. Never hard-code a
  language, and never fill `mission.toml` only to make a build pass.
- The spec must stay under 200 lines. When it grows, move the acceptance cases
  (section 7) to `spec-cases.md` next to it and link that file from the spec.

**Stop here.** Give Alex a summary in `owner_language` (what it does, what it never
does, what waits for approval, expected cost) and wait for an explicit yes. Then set the
status to `APPROVED by Alex on <date>`. Do not write any test or code before that.

### 3. Tests first, from the spec only

Call the `test-writer` agent with one instruction: the path of `spec.md`. It writes
`automations/<name>/tests/test_spec.py` and the fixtures it needs, without seeing any code.

- If the agent lists questions instead of tests, the spec is ambiguous: go back to
  step 2, fix the spec with Alex, call the agent again.
- If the agent is not installed, write the tests yourself **now**, before `main.py`
  has any logic, using only the spec; say so in the final summary.

Run `uv run pytest automations/<name> -q`. The tests must **fail**, and for the right
reason (the function does not exist or returns nothing yet), not because of a typo.
Do not commit yet: the project rule is "tests green before each commit", so these tests
and the code that makes them pass go into the same commit, after step 5.

### 4. Write the code

Write `main.py` (and `prompts.py` if the model is used) following the contract:

- `ACTION_TYPES` copied from the spec. `process_item(item, ctx)` decides for ONE item.
- Check the input first; raise `ValueError` on a bad one. Apply the rules. Call the model
  only if needed, through `ctx.llm.call_model(purpose, system, user, schema=...)`, with
  outside text inside `wrap_untrusted()` in `user`.
- Every side effect: `ctx.gate.execute(Action(type, payload, key, summary))`, with the
  key and payload written in the spec. `process_item` calls no integration.
- `handlers(settings)` returns one function per action type; this is the only place
  where an integration's acting function is used. `run(ctx)` fetches the inputs and
  calls `process_item` for each, catching `ValueError` and `LLMError` per item so one bad
  item does not stop the others.
- A new outside system: one file in `integrations/`, with a fake twin
  (see `docs/recipes/new-integration.md`).

Do not edit the tests to make them pass. If a test contradicts the spec, the test is
wrong: report it. If the spec was wrong, change the spec with Alex first.
Do not change anything in `core/`. If that seems necessary, stop and ask Alex.

### 5. Green

`uv run pytest -q` (whole project) and `uv run ruff check .` must both pass.

### 6. Dry run

Run `uv run python -m core run <name>` (dry run is the default) on the fixtures. Show
Alex the "would do" lines and the actions waiting for approval. Never set
`DRY_RUN=false`, never approve an action yourself, never use real client data here.

### 7. Critic review

Call the `critic` agent on `automations/<name>/` and the integrations it uses.

- Blocker or major finding: write a test that fails because of it, then fix it.
- Minor finding: fix it, or list it under "Known limits" in the automation's README.
- Call the critic again after fixing. After two rounds without the verdict "ship", stop:
  show Alex the remaining findings; he decides whether another round is worth it.
- A finding whose cause is in `core/`: do not change `core/` and do not work around it in
  the automation. The outcome is "blocked by core": write the finding, the failing
  scenario and a proposed change for Alex, then stop.
- A finding that contradicts a decision written in the approved spec: do not apply it.
  List it for Alex with both positions.

### 8. Documents

- `automations/<name>/README.md`: what it does, what it never does, how to run it,
  which actions wait for approval, expected cost, known limits. Plain words.
- `ARCHITECTURE.md`: add the automation and the outside systems it touches.
- `docs/decisions/`: one short note per real choice (model, integration, an action type
  without approval).
- Call the `explainer` agent on the new folder and pass its summary to Alex.

### 9. Check and hand over

Go through [reference/definition-of-done.md](reference/definition-of-done.md) line by
line and report any line that is not true. Then tell Alex the next step:
`/guardrails-evals <name>`. Run it only once steps 5 to 7 are green, and only if
Alex asks; this skill stops here.

## Outputs

`automations/<name>/` complete (`spec.md` approved, `main.py`, tests, fixtures,
`README.md`), updated `ARCHITECTURE.md`, decision notes, the dry-run "would do" list,
the critic's final report, a plain-language summary for Alex.

## Guardrails

- No test and no code before Alex approves the spec.
- No live run, no approval given on Alex's behalf, no real client data in fixtures.
- No call to a sending, paying, deleting or writing API outside a handler behind the gate.
- No change to `core/` or to a test in order to get a green result.
- No new dependency without a decision note. No secret in any file. Never read `.env`.

## Done when

- [ ] Every line of the definition of done is true, or Alex has the list of those that are not.
- [ ] `uv run pytest -q` and `uv run ruff check .` pass.
- [ ] The critic's last verdict is "ship".
- [ ] Alex has the summary and knows that `/guardrails-evals <name>` comes next.
