# core/ — shared plumbing

Every automation imports these modules. Never copy them into an automation.

## The one rule

Automation code never sends, pays, deletes or writes anything directly.
It builds an `Action` and gives it to the gate (`actions.py`).

## What each file does

| File | Role | Main functions |
|---|---|---|
| `actions.py` | **The gate.** Four guards in a fixed order: kill switch, idempotency, approval, dry run. | `Gate.register(type, handler, requires_approval=True)`, `Gate.execute(action)`, `Gate.execute_approved()` |
| `action_types.py` | What an action is and how it can end. | `Action`, `Outcome`, `Result` (also importable from `core.actions`) |
| `approvals.py` | Human approval queue. Called by a person, never by automation code. | `list_pending`, `digest`, `approve(store, id, by)`, `reject(...)`, `retry_failed(...)` |
| `killswitch.py` | Stop everything with a `STOP` file or `KILL_SWITCH=1`. | `is_on`, `stop`, `resume` |
| `llm.py` | The single door to the AI model: spending cap, cost log, fake mode, strict answers. | `LLM.call_model(purpose, system, user, schema=None)` |
| `prompting.py` | Fences outside text as data; checks the model's answer has the exact expected shape. | `wrap_untrusted(text)`, `parse_json_reply(text, schema)` |
| `errors.py` | The three errors of the model door. | `LLMError`, `BudgetExceeded`, `LLMOutputError` |
| `budget.py` | Spending caps: reserves the worst-case cost of a call before it is made. | `reserve(...)`, `settle(...)` |
| `purge.py` | Erases old personal data from the local database. Executes nothing. | `purge(store, days, confirm)` |
| `pricing.toml` | Model prices with their source and verification date. | — |
| `context.py` | What one run works with (settings, database, gate, model). | `build_context(...)`, `recording_handlers(...)` |
| `evals.py`, `eval_cases.py` | Measures an automation on reference cases, without acting. | `run_evals(name)` returns an `EvalReport` |
| `store.py` | SQLite file `data/state.db`: actions, audit, model calls, seen inputs. | `Store(path)` |
| `config.py` | Reads `.env` and `mission.toml` into one `Settings` object. | `load_settings()`, `require_env([...])` |
| `__main__.py` | The command line. Thin glue: only the gate acts. | `python -m core <command>` |
| `log.py` | JSON-lines run log and `redact()`. | `setup_logging`, `log_event`, `redact` |

## Life of an action

```
execute(action) ─► stored ─► pending ──approve──► approved ─► executing ─► executed
                         └► ready (no approval needed) ──────┘          └► failed
                             pending ──reject──► rejected (never runs)
```

- The same `idempotency_key` is stored once. What was stored (and approved) is what runs.
- A dry run stores only **previews**: status `simulated`, under their own key
  (`<key>#dry-run:<run id>`). A preview can never be approved or executed, and the real
  key stays free: a later live run starts from its own content
  (`docs/decisions/0002-*`). Approvals cannot be rehearsed in a dry run.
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

## Contract of an automation

`automations/<name>/main.py` always exposes the same names:

```python
ACTION_TYPES = {"apply_label": False, "send_reply": True}  # action type -> needs human approval
FAKE_RESPONSES = {"classify": '{"category": "lead"}'}      # optional: canned model answers

def process_item(item: dict, ctx: Context) -> dict:
    """Decide what to do with ONE input (a dict with a stable "id").
    Proposes actions through ctx.gate, calls the model through ctx.llm,
    returns the decision. Must not call integrations: reads happen in run()."""

def handlers(settings) -> dict:   # the real work, one function per action type
def run(ctx) -> list[dict]:       # fetch inputs, call process_item for each
```

Only a literal `False` in `ACTION_TYPES` removes the approval step.
Idempotency keys must be built from the input's `id`, for example `f"send_reply:{item['id']}"`.

## Evals

```bash
uv run python -m core.evals <name>   # prints the report, exit code 0 = PASS
```

```python
from core.evals import run_evals
report = run_evals("classify_emails")
report.passed, report.golden_score, report.results, report.summary()
```

File formats and pass rules are at the top of `core/evals.py`. Evals force dry run,
use a throwaway action queue, and record model costs in the real ledger.

## Checking the guards

```bash
uv run pytest                        # all tests, offline, free
uv run python tests/prove_guards.py  # switches each guard off and checks a test fails
```

Lines marked `# GUARD: <name>` in `actions.py` and `llm.py` are the guards.
After touching one, run `prove_guards.py`.

## Command line

`uv run python -m core <command>`: `run <name> [--live]`, `approvals list|approve|reject|retry`,
`execute [name]`, `eval <name>`, `costs`, `stop`, `resume`, `purge --older-than DAYS [--confirm]`. The list with explanations is at
the top of `core/__main__.py`. A real run needs `--live`, `DRY_RUN=false` and `LLM_MODE=live` in `.env`: the fake model
with dry run off is refused with a `ConfigError` before anything starts
(`docs/decisions/0003-*`). Tests opt in with `Settings(allow_fake_model_live=True)`.

## Known limits

- Spending caps hold even with two runs at once: the worst-case cost of each call is
  reserved in one database transaction before the call (`budget.py`). The worst case is
  pessimistic (one token per byte), so a run can stop a little before its cap.
- A request that times out may be billed by the provider although we got no answer. It
  stays counted at its worst-case cost, once. If the SDK retried it (`LLM_MAX_RETRIES`),
  earlier attempts are not counted: set `LLM_MAX_RETRIES=0` for strict accounting.

- `call_model` sends plain text only (no images, no tools). That is deliberate.
- Model "thinking" tokens are billed as output tokens. Keep `max_tokens` modest.
