---
name: handoff
description: Write the documents that hand an automation project over to the client - how it works in plain words, how to start, stop and re-run it, a runbook for failures, the list of accesses and keys (names only), monthly costs, known limits and an optional maintenance offer - in the client's language. Use at the end of a mission, when the user says handoff, handover, delivery, client documentation, runbook, or asks to prepare the end of the mission.
argument-hint: "[who operates it at the client]"
---

# handoff

## Purpose

Leave the client able to run, stop and understand what was built, without Alex.

## When to use

At the end of a mission, once every automation to deliver has a guardrails report
with the line `Verdict: GO`.

## Inputs

1. Read `mission.toml`. If `client_language` is empty, ask for it and stop.
2. Who will operate the automations at the client, and who approves actions.
3. Where it runs (which machine, which scheduler) and whether maintenance is offered.

## Steps

1. **Check readiness.** For each automation in `automations/` (ignore names starting
   with `_`), open `docs/guardrails/<name>-report.md` and read ONLY its line
   `Verdict: ...` (do not interpret the free text). Only `Verdict: GO` clears the
   automation. If the report is missing, the line is missing, or it has any other value
   (`NO-GO`, `PENDING LIVE EVAL`, a typo), the automation is not cleared: stop and tell
   Alex which report and what the line says. Do not write handoff documents for an
   automation that is not cleared.
2. **Collect the facts.** Read each automation's `README.md` and `spec.md`, the reports,
   `ARCHITECTURE.md`, `.env.example` (never `.env`) and the scheduler setup. Run
   `uv run python -m core costs` for measured spending, if there were real runs.
3. **Write `deliverables/03-handoff.md`** from [templates/handoff.md](templates/handoff.md):
   what each automation does and never does, the daily routine of the operator, how
   approvals work, how to start, stop and re-run, the list of accesses, the monthly
   cost, the known limits. Translate commands into steps ("open the Terminal, type...").
4. **Write `deliverables/04-runbook.md`** from [templates/runbook.md](templates/runbook.md):
   one row per failure the operator can meet. Take them from the guardrails reports
   (known limits), the fault catalog of each integration and the error messages of
   `core/`. Each row: what you see, what it probably means, what to do, who to call.
5. **Accesses and keys.** List every account, key and access by **name and location
   only**: who owns it, what it allows, how to renew or revoke it. Add the steps to
   remove Alex's own accesses, with a date.
6. **Costs.** One table: measured figures when real runs exist, estimates otherwise,
   each labelled. Low, expected, high. Name the spending caps and where to change them.
7. **Limits.** One table: the limit, what happens at ten times the volume, what would
   fix it. Include the limits written in each guardrails report.
8. **Maintenance offer** (if wanted): `deliverables/05-maintenance-offer.md` from
   [templates/maintenance-offer.md](templates/maintenance-offer.md).
9. **Tell Alex** in `owner_language` what was written, what he must check with the
   client, and the handoff checklist items that are still open.

## Outputs

`deliverables/03-handoff.md`, `deliverables/04-runbook.md`, and optionally
`deliverables/05-maintenance-offer.md`, all in `client_language`.

## Guardrails

- No secret value in any document: names and locations only. Never read `.env`.
- Every cost figure says "measured on <date>" or "estimate".
- Describe only what exists: check a command works before writing it in a document.
- No promise about results or availability that the proposal did not contain.
- Refuse to proceed for an automation whose report does not have the line `Verdict: GO`.

## Done when

- [ ] Each delivered automation has a report with the line `Verdict: GO`, and the handoff document describes it.
- [ ] A person who never saw the project can find how to stop everything in under a minute.
- [ ] The runbook has at least: nothing ran today, an action is "in doubt", an action
      failed, the spending cap was reached, an outside system changed, a key expired.
- [ ] Accesses are listed without any secret value, with how to revoke Alex's.
- [ ] The documents are in the client's language and the checklist is ready to sign.
