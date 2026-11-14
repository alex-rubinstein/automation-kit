# tests/

Tests of the shared parts of the project (`core/` and `integrations/`). They run
offline, with the fake model, in a temporary folder: they cost nothing and touch nothing.
The tests of an automation live in `automations/<name>/tests/`.

```bash
uv run pytest -q                       # everything
uv run python tests/prove_guards.py    # switches each safety guard off, checks a test fails
```

| File | What it checks |
|---|---|
| `test_guard_proofs.py` | One proof per guard of the gate |
| `test_actions.py`, `test_gate_failures.py` | The gate: approval, duplicates, crashes, tampering, expiry |
| `test_core_basics.py` | Database, kill switch, approvals, safe defaults |
| `test_llm.py`, `test_prompting.py` | Model door: cost log, spending cap, strict answers, outside text |
| `test_evals.py`, `test_eval_cases.py`, `test_context.py` | Eval runner and run context |
| `test_cli.py` | The command line never acts outside the gate |
| `test_config_log.py` | Required variables, JSON-lines logs, masking of personal data |
| `test_mailbox.py` | The stand-in mailbox |
| `test_no_secrets.py` | No key or token in any project file |
| `conftest.py` | Shared test setup · `prove_guards.py` is a script, not a test |

Never edit a test to make it pass. If a test looks wrong, tell Alex.
