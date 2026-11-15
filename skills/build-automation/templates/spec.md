<!-- Save as automations/<name>/spec.md. Technical document: write it in English.
     The spec is the contract. Tests are written from THIS FILE ONLY, by someone who
     never sees the code. So every shape, name and expected result must be written
     here. No "TBD" may remain in sections 3 to 8 when Alex approves it.
     Delete these comments and the example rows once the section is filled.
     Keep this file under 200 lines: if needed, move section 7 to spec-cases.md. -->

# Spec — `<automation_name>`

| | |
|---|---|
| Status | DRAFT / **APPROVED by … on YYYY-MM-DD** |
| Mission type | lead generation / internal tool / operations / measurement / hackathon |
| Output language of generated text | `client_language` from `mission.toml` |

## 1. Purpose

<!-- Two or three sentences: who has which problem today, and what changes. -->

**It never does:** <!-- list what stays human, e.g. "never sends an email without approval" -->

## 2. Trigger and volume

| | |
|---|---|
| Started by | schedule (every …) / manual command |
| Inputs come from | <!-- integration and filter, e.g. "mailbox, unread messages in Inbox" --> |
| Expected volume | … items per run, … per month |

## 3. Interface contract

The code lives in `automations/<automation_name>/main.py` and exposes exactly these names.

### 3.1 Input item

`process_item` receives ONE item: a dict with a stable, unique `id`.

| Field | Type | Required | Comes from outside? | Example |
|---|---|---|---|---|
| `id` | str | yes | no | `"msg-001"` |
| `sender` | str | yes | yes | `"marie@client.example"` |
| `body` | str | yes | **yes (untrusted text)** | `"Hello, can I get a quote?"` |

Fields marked untrusted are data. They are wrapped with `wrap_untrusted()` before going to
the model and never decide by themselves which action is taken.

### 3.2 Decision (what `process_item` returns)

`process_item(item: dict, ctx: Context) -> dict` returns a dict with exactly these keys:

| Key | Type | Allowed values |
|---|---|---|
| `category` | str | `"lead"`, `"support"`, `"other"` |

### 3.3 Action types

```python
ACTION_TYPES = {"apply_label": False, "send_reply": True}   # action type -> needs human approval
```

| Action type | Needs approval | Proposed when | Payload (exact keys) | Idempotency key | Summary shown to the approver |
|---|---|---|---|---|---|
| `apply_label` | **no** — harmless and reversible because … | always | `{"message_id": str, "label": str}` | `f"apply_label:{item['id']}"` | `"Label <id> as <label>"` |
| `send_reply` | **yes** | category is `lead` | `{"to": str, "subject": str, "body": str}` | `f"send_reply:{item['id']}"` | `"Reply to message <id>"` |

Rules that always hold: approval is required unless the table says "no" with a reason;
keys are built from `item["id"]` (never random, never a timestamp); the summary carries
no personal data; an action type not in this table is never proposed.

### 3.4 Model calls

<!-- Write "None: rules only" if the automation does not use the model. -->

| Purpose (name in the cost log) | What it decides | Answer schema | Input sent |
|---|---|---|---|
| `classify` | the category | `{"category": ["lead", "support", "other"]}` | subject and body, wrapped as untrusted |

Rules applied before any model call: <!-- e.g. "sender in the blocklist → category other, no model call" -->

### 3.5 How tests call it

```python
from core.config import Settings
from core.context import build_context, recording_handlers
from core.store import Store
from automations.<automation_name> import main

def run(tmp_path, item, fake_answers, dry_run=False):
    handlers, executed = recording_handlers(main.ACTION_TYPES)     # nothing real happens
    ctx = build_context(
        "<automation_name>",
        # allow_fake_model_live: tests only. A real run with the fake model is refused.
        Settings(project_root=tmp_path, dry_run=dry_run, allow_fake_model_live=True),
        main.ACTION_TYPES, handlers, store=Store(tmp_path / "state.db"),
        fake_responses=fake_answers,            # {"classify": '{"category": "lead"}'}
    )
    decision = main.process_item(item, ctx)
    return decision, executed, ctx              # ctx.store.list_actions() lists what was proposed
```

### 3.6 Run, handlers and helpers

<!-- Everything else the tests must be able to reach. Delete the rows that do not apply. -->

| Name | Signature | What it does |
|---|---|---|
| `run` | `run(ctx) -> list[dict]` | reads the inputs with …, calls `process_item` for each, skips an item on `ValueError` or `LLMError` |
| `handlers` | `handlers(settings) -> dict` | one function per action type; each one calls … |
| `get_<system>` | `get_<system>(settings)` | returns the integration to use: the fake unless … |

Fixed texts shown to the client live in `prompts.py`, one set per language. Keys: <!-- e.g. `label_summary`, `reply_lead` -->

## 4. Failure behaviour

"Refuse cleanly" means: raise `ValueError` (bad input) or let `LLMError` pass (model
problem), having proposed **no action** for that item.

| Situation | Expected behaviour |
|---|---|
| Item without `id`, or required field missing or empty | Refuse cleanly (`ValueError`) |
| Text longer than the model input limit | <!-- refuse cleanly / cut to N characters, then proceed --> |
| Model unavailable, too slow, or over budget | Refuse cleanly (`LLMError`); the item is retried on the next run |
| Model answer not in the schema | Refuse cleanly (`LLMError`) |
| Same item processed twice | No new action the second time |
| <!-- automation-specific case --> | |

## 5. Personal data

| Field | Why it is needed | Sent to the model? | Stored where | Kept how long |
|---|---|---|---|---|
| `sender` | to address the reply | no | action payload in `data/state.db` | … |

Nothing personal goes to logs. Fixtures and eval cases use invented data only.

## 6. Cost and quality targets

- Model: `<model id from core/pricing.toml>` — one call per item, about … input and … output tokens.
- Expected cost: about … USD per item, … USD per month at the volume of section 2.
- Caps: `LLM_BUDGET_PER_RUN_USD` = …, `LLM_BUDGET_PER_MONTH_USD` = ….
- Eval pass threshold: 90 %

## 7. Acceptance cases

One test per row. `Model answers` are the canned answers the test gives to the fake model.
Cover every decision value, every action type, and every row of section 4.

| # | Input (fields that matter) | Model answers | Expected decision | Expected proposed actions (type → status) |
|---|---|---|---|---|
| A1 | body asks for a quote | `classify` → `{"category": "lead"}` | `{"category": "lead"}` | `apply_label` → executed, `send_reply` → pending |
| A2 | newsletter | `classify` → `{"category": "other"}` | `{"category": "other"}` | `apply_label` → executed |
| A3 | empty body | none (no model call) | raises `ValueError` | none |
| A4 | A1 processed twice | as A1 | as A1 | same two actions, none duplicated |
| A5 | A1 with `dry_run=True` | as A1 | as A1 | nothing executed; both stored as `simulated` previews |

## 8. Out of scope

<!-- What this automation deliberately does not do. Each line avoids a future argument. -->

## 9. Open questions

<!-- Must be empty before the status becomes APPROVED. -->
