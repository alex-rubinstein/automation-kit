# 0001 — classify_emails labels without approval

Date: 2026-11-14 · Status: accepted

## Context
classify_emails puts one label on each new email. Asking a human to approve every label
would cost more time than sorting the mailbox by hand.

## Decision
`apply_label` runs without approval. `create_draft_reply` keeps its approval.

## Why
A label is visible only inside the client's mailbox and is removed in one click. A draft
may later be sent to a third party, so a person reads it first.

## Consequences
A wrong label can hide an email in the wrong folder. `NO_APPROVAL_NEEDED` in the guardrail
tests names `apply_label` and nothing else. Alex approved this in the spec (2026-11-14).
