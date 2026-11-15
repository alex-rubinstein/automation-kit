# integrations/

One file per outside system (a mailbox, a CRM, a till, a shop, a phone API).
Automations never talk to an outside system directly: they go through one of these files.

## The rule: every integration has a fake twin

Each file holds:

1. the **interface**: the short list of functions automations may use;
2. a **fake**: a stand-in that works from local files and remembers what it was asked.
   Tests, evals and dry runs use the fake, so they need no account and no network;
3. later, the **real** class with the same functions, which reads its credentials with
   `require_env([...])` from `core/config.py` (never hard-coded).

## Reading and acting are different

- Functions that only **read** (`list_new`) may be called from `run()` in an automation.
- Functions that **act** (send, write, label, delete, pay) are used only inside
  `handlers()` of an automation, so that the gate in `core/actions.py` decides whether
  they run. `process_item` calls no integration at all.

## Choosing the fake or the real one

Each integration file offers one function, `get_<system>(settings)`, that returns the
object to use. It returns the fake unless the real one is asked for explicitly with a
variable such as `MAILBOX_MODE=real` (read with `require_env`, together with the
credentials). Automations call that function inside `run()` and `handlers()`; they never
build a real client themselves. Until a real class exists, the function returns the fake.

## What is here

| File | System | Reads | Acts |
|---|---|---|---|
| `mailbox.py` | a mailbox | `list_new()` | `apply_label()`, `create_draft()` |

`FakeMailbox(folder)` reads one JSON file per message:

```json
{"id": "msg-001", "sender": "marie@client.example", "subject": "Quote",
 "body": "Hello, can I get a quote?", "received_at": "2026-11-14T09:00:00+00:00"}
```

`FakeMailbox(folder, fail_with=ConnectionError())` simulates an outage.

To add a system, follow `docs/recipes/new-integration.md`.
