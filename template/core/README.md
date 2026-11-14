# core/ — shared plumbing

Every automation imports these modules. Never copy them into an automation.

## The one rule

Automation code never sends, pays, deletes or writes anything directly.
It builds an `Action` and gives it to the gate (`actions.py`).

## What each file does

| File | Role | Main functions |
|---|---|---|
| `actions.py` | **The gate.** Four guards in a fixed order: kill switch, idempotency, approval, dry run. | `Gate.register(type, handler, requires_approval=True)`, `Gate.execute(action)`, `Gate.execute_approved()` |
| `approvals.py` | Human approval queue. Called by a person, never by automation code. | `list_pending`, `digest`, `approve(store, id, by)`, `reject(...)`, `retry_failed(...)` |
| `killswitch.py` | Stop everything with a `STOP` file or `KILL_SWITCH=1`. | `is_on`, `stop`, `resume` |
| `llm.py` | The single door to the AI model: spending cap, cost log, fake mode, strict answers. | `LLM.call_model(purpose, system, user, schema=None)` |
| `prompting.py` | Fences outside text as data; checks the model's answer has the exact expected shape. | `wrap_untrusted(text)`, `parse_json_reply(text, schema)` |
| `errors.py` | The three errors of the model door. | `LLMError`, `BudgetExceeded`, `LLMOutputError` |
| `pricing.toml` | Model prices with their source and verification date. | — |
| `store.py` | SQLite file `data/state.db`: actions, audit, model calls, seen inputs. | `Store(path)` |
| `config.py` | Reads `.env` and `mission.toml` into one `Settings` object. | `load_settings()` |
| `log.py` | JSON-lines run log and `redact()`. | `setup_logging`, `log_event`, `redact` |

## Life of an action

```
execute(action) ─► stored ─► pending ──approve──► approved ─► executing ─► executed
                         └► ready (no approval needed) ──────┘          └► failed
                             pending ──reject──► rejected (never runs)
```

- The same `idempotency_key` is stored once. What was stored (and approved) is what runs.
- A `failed` action is never retried automatically. A person checks the outside
  system, then calls `retry_failed`.
- An action left in `executing` means a run crashed mid-action. It is never run
  again automatically: the gate answers `in_doubt` and logs an error. A person
  checks the outside system, then calls `retry_failed` if it did not happen.
- An approval is tied to the exact content approved, and expires after
  `APPROVAL_MAX_AGE_HOURS` (72 by default). Otherwise the action goes back to `pending`.

## Minimal example

```python
from core.actions import Action, Gate
from core.config import load_settings
from core.store import Store

settings = load_settings()
gate = Gate(Store(settings.db_path), settings, run_id="2026-11-14-a", automation="demo")
gate.register("send_email", send_email_handler)            # needs approval (default)
gate.register("apply_label", label_handler, requires_approval=False)

result = gate.execute(Action("send_email", {"to": "..."}, "send_email:msg-42", "Reply to msg-42"))
print(result.outcome)   # pending_approval
```

## Checking the guards

```bash
uv run pytest                        # all tests, offline, free
uv run python tests/prove_guards.py  # switches each guard off and checks a test fails
```

Lines marked `# GUARD: <name>` in `actions.py` and `llm.py` are the guards.
After touching one, run `prove_guards.py`.

## To complete (written minimal on purpose)

`config.py` and `log.py` hold only what the safety core needs. Still to add:

- `config.py`: a check that names every missing required variable at start;
  settings for each integration (`GMAIL_…`, `HUBSPOT_…`); a `.env.example`.
- `log.py`: log rotation, a `LOG_LEVEL` setting, tests for `setup_logging`.
- `__main__.py` (not written yet): the command line `run`, `approvals`,
  `execute`, `eval`, `costs`, `stop`, `resume` described in `DESIGN.md` 5.4.

## Known limits

- The budget check prices the next call with an estimate (3 characters per
  token, full `max_tokens` output). It is cautious, not exact.
- `call_model` sends plain text only (no images, no tools). That is deliberate.
- Model "thinking" tokens are billed as output tokens. Keep `max_tokens` modest.
