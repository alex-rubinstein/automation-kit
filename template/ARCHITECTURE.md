# Architecture

A plain-language map of this project. Update it whenever an automation or an outside
system is added.

## The folders

- **`automations/`** — the work the project does. One folder per automation, each with
  its spec, code, tests, eval cases and sample inputs.
- **`integrations/`** — the doors to outside systems (mailbox, CRM, shop...). One file
  per system, each with a fake twin for tests.
- **`core/`** — shared plumbing that every automation uses and nobody copies: settings,
  the local database, the action gate, the approval queue, the kill switch, the door to
  the AI model, logs, evals and the command line.
- **`tests/`** — tests of `core/` and `integrations/`. Tests of an automation live in
  its own folder.
- **`docs/`** — decisions, guardrail reports, how-to recipes.
- **`deliverables/`** — documents written for the client, in the client's language.
- **`data/`** — the local database `state.db` (not in git). **`logs/`** — run logs (not in git).

## How one run flows

```
inputs ──► run() reads them through an integration (read-only)
              │
              ▼
        process_item(item, ctx)        one input at a time
              │  rules first, then the AI model if needed (core/llm.py:
              │  spending cap, cost log, outside text fenced as data)
              ▼
        Action(type, payload, key, summary)
              │
              ▼
        THE GATE (core/actions.py) asks, in this order:
          1. kill switch on?            → blocked
          2. already handled?           → duplicate / in doubt
          3. approved by a human?       → otherwise waits in the approval queue
             approval still valid?      → otherwise asks again
          4. dry run?                   → "would do", nothing happens
              │ all clear
              ▼
        handler → integration → outside world
              │
              ▼
        audit log (data/state.db, cannot be edited)
```

A person approves or rejects waiting actions with `uv run python -m core approvals ...`,
then `uv run python -m core execute` carries out what was approved.

## Automations in this project

| Automation | What it does | Outside systems | Actions needing approval |
|---|---|---|---|
| `classify_emails` | Labels each new email and prepares a draft reply for leads and support | Mailbox (`integrations/mailbox.py`, fake only) | `create_draft_reply` (`apply_label` runs without approval, see `docs/decisions/0001-*`) |

## Where to look when...

| You want to | Open |
|---|---|
| change what an automation decides | `automations/<name>/spec.md`, then `main.py` |
| change a prompt | `automations/<name>/prompts.py`, then re-run the evals |
| know why something was or was not sent | `uv run python -m core approvals list`, table `audit` in `data/state.db`, `logs/` |
| change a spending cap or switch dry run off | `.env` (names and meaning in `.env.example`) |
| connect a new outside system | `docs/recipes/new-integration.md` |
| stop everything now | `uv run python -m core stop` (or create a file named `STOP` here) |
