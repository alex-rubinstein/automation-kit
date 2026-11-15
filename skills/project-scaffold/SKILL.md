---
name: project-scaffold
description: Create a new automation project from the automation-kit template - folder structure, Python environment with uv, secrets handling, tests, logs, CLAUDE.md. Run it at the start of a mission build or of a hackathon, in an empty folder or in a mission folder created by mission-kickoff.
argument-hint: "[target-folder]"
disable-model-invocation: true
---

# project-scaffold

## Purpose

Give a mission a working, tested project in a few minutes, identical in shape to every
other project made with the kit.

## When to use

- After `scope-and-quote`, when the build starts.
- At the start of a hackathon, right after `hackathon-sprint`.

It runs only when Alex types `/project-scaffold` (it creates many files).

## Inputs

1. The target folder (default: the current folder).
2. `client_language` (`fr` or `en`): ask **first** if `mission.toml` is absent or the
   field is empty.
3. Mission type: `freelance` or `hackathon`. Client name.

## Steps

1. **Find the kit.** Read the one-line file `~/.claude/automation-kit.path`. If it is
   missing, tell Alex to run `install.sh` from the kit folder, and stop.
2. **Check the target.** If its path contains `Mobile Documents`, `iCloud` or `Dropbox`,
   warn Alex that synced folders break git and Python environments, suggest
   `~/Projects/<client>` and wait for his choice.
3. **Copy the template** by running:
   `bash "${CLAUDE_SKILL_DIR}/scaffold.sh" "<kit path>" "<target folder>"`
   The script never overwrites: files that already exist (for example `mission.toml`
   and `deliverables/` from `mission-kickoff`) are kept. It refuses a folder that holds
   anything other than a mission folder. If it refuses, show its message to Alex; do not
   work around it. The example automation `classify_emails` is copied as a model to read,
   without its guardrails report: it is not cleared in the new project.
4. **Fill `mission.toml`**: `client_name`, `client_language`, `mission_type`. Keep
   `owner_language` and `[pricing]` as they are unless Alex says otherwise.
5. **Install and check**, from the target folder:
   `uv sync`, then `git init` (only if there is no `.git` folder), then
   `uv run pytest -q`, `uv run ruff check .` and `uv run python tests/prove_guards.py`.
   All three must pass. If one fails, show the output and stop: do not "fix" `core/`.
6. **First commit** (only if you ran `git init`): `git add -A` and commit with the
   message "Project created from automation-kit". Check first that `git status` does not
   list a `.env` file.
7. **Tell Alex**, in `owner_language`:
   - the project is ready and its tests pass (give the numbers);
   - he must create `.env` himself: `cp .env.example .env`, then fill the values by hand;
     Claude never reads that file;
   - the three commands to remember: `uv run pytest -q`,
     `uv run python -m core run <name>` (simulation), `uv run python -m core stop`;
   - next step: `/build-automation <name>`.

## Outputs

A project folder with `core/`, `integrations/`, `automations/`, `tests/`, `docs/`,
`deliverables/`, `CLAUDE.md`, `ARCHITECTURE.md`, `README.md`, `mission.toml`,
`.env.example`, `.gitignore`, an installed Python environment and green tests.

## Guardrails

- Never overwrite an existing file. Never delete anything in the target folder.
- Never create, read or fill `.env`.
- Never change the copied `core/` files.
- Do not push to GitHub or create a remote repository: Alex does that himself.
- Do not create an automation here: that is `build-automation`.

## Done when

- [ ] `mission.toml` has a client name, a mission type and `client_language`.
- [ ] `uv run pytest -q`, `uv run ruff check .` and `tests/prove_guards.py` pass in the new project.
- [ ] No `.env` file exists unless Alex created it, and none is tracked by git.
- [ ] Alex has the three commands and knows the next step.
