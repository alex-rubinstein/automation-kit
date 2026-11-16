# 0002 — A dry run leaves only previews

Date: 2026-11-14 · Status: accepted

## Context

A dry run used to store its actions like a real run (`ready` or `pending`, under the
real idempotency key). A later live run then found that row and used its stored
content: a guess made by the fake model during a dry run could be applied for real.

## Decision

In a dry run the gate stores each new action as a preview: status `simulated`, under
its own key (`<key>#dry-run:<run id>`). Nothing can approve or execute a `simulated`
row, and the real key stays free, so a live run always starts from its own content.

## Why

One line in `Gate.execute` and no change to the database. The other option, deleting
dry-run rows at the start of a live run, needed a delete path in a store that has none.

## Consequences

Approvals cannot be rehearsed in a dry run: the preview says "would do after a human
approval". Previews pile up in `data/state.db`; they are harmless. Code that looks for
past work must check `status == "executed"` (as `classify_emails` does).

Update: `uv run python -m core purge --older-than <days> --confirm` now deletes old previews.
