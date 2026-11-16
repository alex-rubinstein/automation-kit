# Automation project

Automations for one client, built with automation-kit: Python scripts that read
inputs, decide (with rules and, when needed, an AI model) and propose actions.
Nothing visible to a third party happens without passing the safety gate and,
by default, without a human approval.

## Install

Needs macOS or Linux and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env    # then fill in the values by hand
uv run pytest -q
```

## Everyday commands

```bash
uv run python -m core run <name>                      # dry run: shows what it would do
uv run python -m core approvals list                  # what waits for your decision
uv run python -m core approvals approve 12 --by Alex  # or: reject 12 --by Alex
uv run python -m core execute                         # carry out what was approved
uv run python -m core costs                           # model spending this month
```

A real run needs two things: `DRY_RUN=false` in `.env` **and** `--live` on the command:

```bash
uv run python -m core run <name> --live
```

## Stop everything

```bash
uv run python -m core stop      # or create an empty file named STOP in this folder
uv run python -m core resume
```

While stopped, no action is executed and no model call is made.

## Protecting `.env`

`.claude/settings.json` tells Claude Code not to read `.env` and every `.env.*` variant
(`.env.local`, `.env.production`, `.env.backup`, any other name), and not to edit the usual
ones, wherever in the project it was started. A deny rule cannot make an exception, so the
`.env.*` part is written as patterns that skip the exact name `.env.example`, which stays
readable: it holds names, never values. Deny rules reduce the risk but are **not airtight**: a shell command or a
script can still read a file without naming it. While developing, use API keys with
a spending limit set at the provider, so a leak costs little.

## Read next

- `ARCHITECTURE.md` — how the project is organised and how a run flows.
- `core/README.md` — the safety rules.
- `automations/README.md` — the shape of an automation.
- `docs/recipes/` — scheduling, new integrations, web pages, browser automation.
- `CLAUDE.md` — the rules Claude follows when working in this project.
