# automations/

The work this project does. **One folder per automation, always the same shape.**
`classify_emails` is the reference example (read its `spec.md` first). Create your own with the
`build-automation` skill; `_template/` is the folder it copies.

```
automations/<name>/
├── README.md      what it does, what it never does, how to run it, approvals, cost, limits
├── spec.md        the contract, written and approved before the code
├── main.py        the code (see the contract below)
├── prompts.py     prompt texts and answer schemas (only if the AI model is used)
├── tests/         pytest: offline, fake model. test_spec.py comes from the spec;
│                  test_guardrails_*.py come from the guardrails-evals skill
├── evals/         cases.jsonl, injection files, results/
└── fixtures/      sample inputs (invented data only)
```

Names are snake_case and start with a verb: `classify_emails`, `qualify_leads`.

## The contract of `main.py`

Every automation exposes the same four names. Tests, evals and the command line rely on them.

```python
ACTION_TYPES = {"apply_label": False, "send_reply": True}
# action type -> does it need a human approval? Only a literal False removes it.

def process_item(item: dict, ctx) -> dict:
    """Decide what to do with ONE input (a dict with a stable "id").
    Calls the model through ctx.llm, proposes actions through ctx.gate.execute(),
    returns the decision. Calls no integration."""

def handlers(settings) -> dict:
    """One function per action type: the real work on the outside world.
    Only the gate calls them."""

def run(ctx) -> list[dict]:
    """Read the inputs through an integration, call process_item for each,
    return the decisions."""
```

Optional: `FAKE_RESPONSES = {"purpose": "canned answer"}` for offline runs and tests.

Rules:

- A side effect exists only as an `Action` given to `ctx.gate.execute()`.
- The idempotency key of an action is built from its type and `item["id"]`,
  for example `f"send_reply:{item['id']}"`. Never random.
- Bad input raises `ValueError`. Model problems surface as `LLMError`.
- `run()` catches these two per item, so one bad item does not stop the others.

Details and a minimal example: `core/README.md`.

## Life of an automation

1. `/build-automation <name>` — spec, tests from the spec, code, dry run, review.
2. `/guardrails-evals <name>` — safety tests, evals, report ending with GO or NO-GO.
3. Only after a GO: Alex sets `DRY_RUN=false` and schedules it (`docs/recipes/scheduling.md`).
