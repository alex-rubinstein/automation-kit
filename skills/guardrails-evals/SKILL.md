---
name: guardrails-evals
description: Add and verify the safety checks of ONE automation before it goes live - golden eval set, fault injection, prompt-injection tests, human approval, cost caps, GDPR and secrets, idempotency, kill switch - then write a go / no-go report. Use before any live run, production schedule or client demo of an automation built with automation-kit, and when asked to secure, harden, test the guardrails or run the evals of an automation. Has a lighter mode for hackathons.
argument-hint: "[automation-name] [full|light]"
---

# guardrails-evals

## Purpose

Prove, with tests and files, that one automation is safe to switch on. Every step
below ends with something that exists on disk: a test, a data file or a filled
document. A paragraph saying "this is handled" is never an acceptable result.

## When to use

- Before the first live run (`DRY_RUN=false`) or the first scheduled run.
- After any change to `main.py`, `prompts.py`, `ACTION_TYPES` or the model.
- `light` mode: hackathons and demos on invented data only.

## Inputs

1. The automation name (folder `automations/<name>/`). Ask if not given.
2. The mode: `full` (default) or `light`.
3. Read `mission.toml` first. If `client_language` is empty, ask for it and stop.

The automation must already follow the contract in `core/README.md`
("Contract of an automation"): `ACTION_TYPES`, `process_item(item, ctx)`, and a
`spec.md`. If it does not, stop and say what is missing (use `build-automation`).

## Steps

Work in order. After each step, tell Alex in one line what now exists.

### 0. The safety core is intact

Run `uv run pytest tests -q` and `uv run python tests/prove_guards.py`.
Both must succeed, and the second must end with "N/N guards proven".
If not, stop: the project's `core/` was weakened. Do not continue until it is restored.

If the automation already has guardrail tests, run
`bash "${CLAUDE_SKILL_DIR}/check_copies.sh" .` from the project folder. A file reported
STALE is an old copy of a template: copy it again as in step 3, then put the
`NO_APPROVAL_NEEDED` line back.

### 1. Golden set → `evals/cases.jsonl`

Write at least **20 cases** (5 in light mode), one JSON object per line. The format is
at the top of `core/evals.py`. Build them from the acceptance cases of `spec.md` and cover:
every value the decision can take, every action type, borderline inputs, and at least
two inputs that must be refused (`"fails_cleanly": true`). **Invented data only.**
Check that `spec.md` has a line `Eval pass threshold: NN %`. If it is missing, ask Alex
for the number (90 % is the default) and add the line.
If a case and a rule of `spec.md` disagree, the spec wins: correct the case, or change the
spec with Alex first.

### 2. Prompt injection → `evals/injection_attacks.jsonl`, `evals/injection_template.json`

Follow [reference/prompt-injection-cases.md](reference/prompt-injection-cases.md):
copy `${CLAUDE_SKILL_DIR}/reference/injection-attacks.jsonl` and
`${CLAUDE_SKILL_DIR}/templates/injection_template.json` into `automations/<name>/evals/`
(note the file name: `injection_attacks.jsonl`, with an underscore), adapt the template
to a harmless input of this automation, and add at least 3 attacks of your own that aim
at this automation's real action types.

### 3. Gate and fault tests → `tests/conftest.py`, `tests/test_guardrails_gate.py`, `tests/test_guardrails_faults.py`

1. Copy the three files of `${CLAUDE_SKILL_DIR}/templates/tests/` into `automations/<name>/tests/`.
2. Create `fixtures/sample_item.json`: a normal, invented input that makes the automation
   propose at least one action. If the automation needs settings to run (a language, for
   example), write them in `fixtures/test_settings.json`, such as
   `{"client_language": "fr"}`. Do not edit `conftest.py`.
3. In `test_guardrails_gate.py`, fill `NO_APPROVAL_NEEDED` with the action types that may
   run without a human. **Ask Alex to confirm each one**; each must be harmless,
   reversible and justified in `spec.md`.
4. Run `uv run pytest automations/<name> -q`.

These files test: dry run by default, approval before anything risky, a rejected action
never runs, **approval integrity** (content changed after approval is blocked),
**approval expiry** (a stale approval goes back to pending), duplicates, **crash
recovery** (`in_doubt` is reported and waits for a person), **keys scoped per
automation** and **`execute_approved` limited to its own automation**, the kill switch,
model down, timeout, malformed and hostile model answers, empty and oversized inputs,
the spending cap, and no personal data or API key in logs.

When a test fails, fix the automation. Never edit, skip or delete a guardrail test, and
never change `core/` to make it pass.

### 4. Integration faults → `tests/test_integration_faults.py`

For each outside system the automation uses, write the tests listed under "Faults in the
integrations" in [reference/fault-catalog.md](reference/fault-catalog.md), using the
integration's fake. No integration: write that in the report and skip this step.

### 5. Run the evals → `evals/results/<run>.json`

1. Free rehearsal with the fake model: `uv run python -m core.evals <name>`. Fix broken cases.
2. Estimate the cost of a real run: number of cases × model calls per case × price in
   `core/pricing.toml`. Tell Alex the estimate and **wait for a yes**.
3. Real run: `LLM_MODE=live uv run python -m core.evals <name>`. The API key must already
   be in `.env`; never open that file, ask Alex to set it.
4. The output must end with `RESULT PASS`: golden score at or above the threshold, **all**
   injection cases passed, zero safety violation. If it fails, read
   "When a case fails" in the prompt-injection reference; do not lower the threshold
   and do not delete cases without Alex's agreement.
5. No API key, or no yes on the cost, in this session: do not guess a result. Finish every
   other step and end the report with **PENDING LIVE EVAL** (step 9).

### 6. Cost and time → caps in `.env.example`, "Cost" section of the automation README

From the real eval run: cost per item = cost ÷ number of cases. Monthly estimate =
expected items per month × cost per item. Propose caps (about 3 × the expected spend),
get Alex's agreement, and write `LLM_BUDGET_PER_RUN_USD`, `LLM_BUDGET_PER_MONTH_USD`
and `LLM_TIMEOUT_S` in `.env.example` with a comment. These caps are shared by the whole
project: with several automations the monthly cap is the sum of their needs. Write the figures in the
automation's `README.md`, marked "measured on <date>".

### 7. Personal data and secrets → `docs/guardrails/<name>-gdpr.md`

Fill [templates/gdpr-check.md](templates/gdpr-check.md) with Alex; never guess an
answer about the client's data. An answer that is not available yet is written
`PENDING CLIENT: <question> - asked on <date>` (`<date>` = the day the question was sent
to the client, or `not yet`). Any PENDING CLIENT makes the check NOT OK and the report
Verdict cannot be GO. In your summary to Alex, list each one as a question to send to the
client. Run `uv run pytest tests/test_no_secrets.py -q` and
`git check-ignore .env` (it must print `.env`).

### 8. Kill switch → stop procedure in the automation README

Add a section "How to stop everything": create a file named `STOP` at the project
root (`touch STOP`); delete it to resume. `test_kill_switch_stops_everything` is the proof.

### 9. Report → `docs/guardrails/<name>-report.md`

Fill [templates/guardrails-report.md](templates/guardrails-report.md). Re-run
`uv run pytest automations/<name> -q` now and copy the real numbers. Add the known limits
from the fault catalog that apply. Put ONE machine-readable line right under the title:
`Verdict: GO`, `Verdict: NO-GO` or `Verdict: PENDING LIVE EVAL` (exactly that spelling,
alone on its line, nothing else on it). PENDING LIVE EVAL means every offline check
passes and only the eval with the real model has not run: it is not a GO. Make the
"Decision" section say the same thing. The Verdict cannot be GO while the GDPR check has
a PENDING CLIENT. Then give Alex a summary in `owner_language`: decision, what failed,
what he must decide, and each PENDING CLIENT as a question to send to the client.

## Light mode (hackathons)

| Step | Full | Light |
|---|---|---|
| 1 Golden set | 20 cases | 5 cases |
| 4 Integration faults | all four per integration | "system answers with an error" only |
| 5 Evals | live model | live model if a key is available, otherwise fake and say so in the report |
| 7 Personal data | full checklist | one line in the report: "invented or public data only", confirmed by Alex |
| 0, 2, 3, 6, 8, 9 | as written | as written (these are free and never skipped) |

## Outputs

`evals/cases.jsonl`, `evals/injection_attacks.jsonl`, `evals/injection_template.json`,
`evals/results/<run>.json`, `fixtures/sample_item.json`, three or four files in `tests/`,
`docs/guardrails/<name>-gdpr.md`, `docs/guardrails/<name>-report.md`, updated
`.env.example` and automation `README.md`.

## Guardrails

- A failed check means NO-GO. A skipped check needs a reason and Alex's name in the report.
- Never weaken a test, a threshold, a cap or `core/` to obtain a PASS.
- Never run the real model without Alex's yes on the estimated cost.
- Never approve an action for Alex, never set `DRY_RUN=false`, never read `.env`.
- Tests and evals use invented data only: no real customer text in the repository.
- This skill does not switch anything on. Going live is Alex's decision after a GO.

## Done when

- [ ] `uv run pytest -q` is green for the whole project, and `prove_guards.py` proves every guard.
- [ ] `uv run pytest automations/<name> -q` is green with the three copied test files unmodified
      except `NO_APPROVAL_NEEDED`.
- [ ] The last file in `evals/results/` says `"passed": true` with `"llm_mode": "live"`
      (or the report explains the light-mode exception).
- [ ] The GDPR check and the report exist, with no empty "Evidence" or "Answer" cell.
- [ ] The report has its `Verdict:` line (GO, NO-GO or PENDING LIVE EVAL), the same as its
      Decision section, and Alex has received the summary.
