---
name: scope-and-quote
description: Turn a diagnostic into a scoped and priced proposal for an automation mission - scope, exclusions, assumptions, client prerequisites, risks, milestones, monthly running cost (API and hosting) and a price computed from the day rate. Use after mission-kickoff, when the user asks for a quote, a proposal, an estimate, a scope, or how many days a mission will take.
argument-hint: "[processes to include]"
---

# scope-and-quote

## Purpose

Produce a proposal the client can sign: what will be built, what will not, what it
costs to build and what it costs to run each month.

## When to use

After `mission-kickoff`, once Alex and the client have agreed which processes to pursue.

## Inputs

1. Read `mission.toml` (`client_language`, `day_rate`, `currency`). If `client_language`
   is empty, ask for it and stop.
2. `deliverables/01-diagnostic.md` and `docs/discovery-notes.md`.
3. The processes selected (default: the top three), a deadline if any, and whether the
   client wants maintenance.

## Steps

1. **Scope each automation.** For each selected process write: what is in scope (as
   things the client will see working), what is out of scope, the assumptions, and the
   client prerequisites: accesses and API keys, test data, **a named person who approves
   actions**, a machine where it runs.
2. **Estimate the build** with [reference/estimation-guide.md](reference/estimation-guide.md):
   a size per automation (S, M, L) with a one-line reason, then the fixed lines
   (scaffold, guardrails and evals, handoff, contingency). Show the arithmetic.
3. **Estimate the monthly running cost** per automation with the formula of the guide:
   model calls, hosting, any paid service. Give low, expected and high. Read prices from
   `core/pricing.toml` if the project is scaffolded, otherwise from the kit's
   `template/core/pricing.toml`, and state the date they were verified.
4. **List the risks**: limit, impact, how it is reduced. Always include: the client's
   tools may change, the approver may lack time, model quality is measured not guaranteed.
5. **Legal and ethics check**: who is the data controller (normally the client), whether
   third parties are contacted and on what basis, whether the terms of the tools allow
   automated access. Anything unclear becomes a prerequisite, not an assumption.
6. **Milestones.** Two to four, each ending with a demo on the client's own examples and
   an amount due. First milestone: the quick win.
7. **Maintenance option**: a monthly line (half a day by default) covering monitoring,
   small fixes and price updates.
8. **Write** `docs/estimate-workings.md` (owner language: every calculation, every
   assumption) and `deliverables/02-proposal.md` from
   [templates/proposal.md](templates/proposal.md) in `client_language`.
9. **Tell Alex** in `owner_language`: total days and price, monthly running cost, the
   three assumptions that move the price most, what to check before sending.

## Outputs

- `deliverables/02-proposal.md`
- `docs/estimate-workings.md`

## Guardrails

- Every number shows its formula in the workings file. No rounding that hides a line.
- Prices are quoted excluding VAT, and the document says so.
- Promise deliverables, never outcomes ("a tool that drafts replies", not "30 % more sales").
- State that running costs are paid by the client on the client's own API key and accounts.
- State what is excluded: this avoids most disputes.
- Never send the proposal: Alex reviews and sends it himself.

## Done when

- [ ] Each automation has scope, exclusions, assumptions and prerequisites.
- [ ] Days × day rate adds up to the stated price; the fixed lines are visible.
- [ ] Running cost has low, expected and high, with the price date.
- [ ] Risks, milestones with demos, validity date and VAT mention are present.
- [ ] The proposal is in the client's language and fits on two to three pages.
