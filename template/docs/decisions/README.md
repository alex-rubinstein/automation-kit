# docs/decisions/

One short note per real choice, so that in six months anyone (including you) can see
why the project is the way it is.

## When to write one

- a new dependency or outside service;
- the model chosen for an automation, when it is not the default;
- an action type allowed to run without human approval;
- any change inside `core/`;
- a choice between two reasonable options that someone could question later.

## Format

Copy `0000-template.md` to `NNNN-short-title.md` (next free number). Four headings,
15 lines at most. Never edit an old note to change the decision: write a new one that
says it replaces the old one.

## Example

```markdown
# 0001 — Label emails without approval

Date: 2026-11-20 · Status: accepted

## Context
classify_emails puts a label on each incoming email. Approving every label by hand
would cost more time than sorting the mailbox manually.

## Decision
`apply_label` runs without approval. `send_reply` keeps its approval.

## Why
A label is visible only inside the client's mailbox and can be removed in one click.

## Consequences
A wrong label can hide an email in the wrong folder: the weekly report lists every
label applied. `NO_APPROVAL_NEEDED` in the guardrail tests names `apply_label`.
```
