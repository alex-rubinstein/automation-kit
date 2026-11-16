# Known limits of the kit

What the kit does not do, or does only up to a point. One line per limit: what it is,
what happens at ten times the volume, and what would fix it. State on 2026-11-15.
Nothing here is hidden behaviour: each limit is either tested as such or written in the code.

## Approvals and actions

| Limit | At 10× the volume | Fix |
|---|---|---|
| The approver is a name typed on the command line; there is no login. | More people approve; a typed name proves little. | An approval page with a login (`docs/recipes/web-ui.md`). |
| Approvals are given from a terminal. | The queue grows; approvals older than 72 hours expire and must be redone. | The approval page; a named person with a daily slot; `APPROVAL_MAX_AGE_HOURS` (30 days at most). |
| Approvals cannot be rehearsed in a dry run: a dry run only shows previews. | Same. | Rehearse on a test copy of the project with the fake integrations. |
| Nothing technical stops code from calling an outside API without the gate; it is a rule checked by the `critic` agent and by tests. | More code, more places to check. | Keep acting functions inside `handlers()` only; run the critic on every change. |
| Whoever can write `data/state.db` can change it. The approval signature catches accidents and partial edits, not a determined person with access to the file. | Same. | File permissions; a machine only the operator uses. |
| After a crash in the middle of an action, the action is "in doubt" and waits for a person. Retrying an action that is in fact still running would run it twice. | More in-doubt actions to check by hand. | Handlers that pass the idempotency key to the outside system, so a repeat is refused there. |
| A failed action is never retried automatically. | More manual retries (`approvals retry`). | A retry rule per action type, only for errors known to be safe. |
| The `KILL_SWITCH` variable is read when a run starts. | Same. | Use the `STOP` file: it is checked before every action and model call. |
| An action type that needs no approval, left "ready" by a stopped run, executes its stored content when the same input comes back after `resume`. | More stale content after a long stop. | Only harmless, reversible action types may skip approval. |
| A model can be fooled by hostile text. The kit limits the damage (closed answer formats, no tools, human approval); 18 attack texts passing is not a proof. | More inputs, more attempts. | Add attacks seen in real inputs to the eval set; keep approval on everything a third party sees. |
| Evals only see actions that go through the gate. | Same. | `process_item` must not call integrations (critic check). |

## Cost of the AI model

| Limit | At 10× the volume | Fix |
|---|---|---|
| The cost reserved before a call is a worst case (one token per byte, full `max_tokens`), so a run can stop a little before its cap. | Caps are reached sooner than the real spend suggests. | Keep `max_tokens` modest; raise the cap knowingly. |
| A call that times out may still be billed. It is counted once at its worst case; attempts retried before it are not counted. | More timeouts, more uncounted attempts. | `LLM_MAX_RETRIES=0`; compare `costs` with the provider's invoice each month. |
| Spending caps are shared by the whole project, not set per automation. | One busy automation can use up the month for the others. | Per-automation caps (not built); separate projects for big automations. |
| Prices come from `core/pricing.toml`, a snapshot with a verification date. Only base prices are known (no cache or batch discount). | A price change makes every figure wrong at once. | Check the prices at each handoff and every three months. |
| Only Anthropic models, plain text in and out: no image, no tool use, no streaming. | Same. | Extend `core/llm.py`; each addition needs its own safety review. |
| A real run needs `LLM_MODE=live` and an API key even for an automation that never calls the model. | Same. | A key with a small spending limit at the provider. |
| Inputs are processed one at a time, one model call after the other. | A run takes ten times longer (a few seconds per call). | Batch requests or several workers (not built). |

## Personal data

| Limit | At 10× the volume | Fix |
|---|---|---|
| `purge --older-than <days> --confirm` must be run by someone or by a schedule; it does not run by itself, and without `--confirm` it only counts. | More data kept too long if forgotten. | The monthly cron line of `docs/recipes/scheduling.md`. |
| `purge` does not touch actions still waiting for a person, the audit trail, the list of inputs already seen, the approver names, or the files in `logs/`. | Old waiting actions pile up. | Reject or handle old actions first; delete old log files by hand. |
| Masking covers email addresses, phone numbers and IBANs, not names or postal addresses; a date or a long number can be masked by mistake. | Same. | Log identifiers, never content; summaries without personal data (critic check). |
| What is sent to the model goes to the provider, under its own retention terms. | Same. | Send only the fields needed; state it in the GDPR check and the handoff. |
| The rules that stop Claude Code from reading `.env` cover file tools and common shell commands, not every script. | Same. | API keys with a spending limit; never paste a key in a conversation. |
| The GDPR check is a working checklist, not legal advice. | Same. | A lawyer when sensitive data or large volumes are involved. |

## Storage and running

| Limit | At 10× the volume | Fix |
|---|---|---|
| Everything is in one SQLite file on one machine. | Still fine for tens of thousands of actions a month; several runs at once wait for each other and give up after 30 seconds. | One run at a time; a database server if several machines are needed. |
| A project inside iCloud or Dropbox can corrupt the database and the Python environment. | Same. | Keep projects in a plain folder such as `~/Projects`. |
| No migration: if `core/store.py` changes its tables, an older `state.db` fails with a "no such column" error (nothing is executed). | Same. | Change the tables by hand, or start a new file after a purge. |
| GitHub Actions starts empty each time: no approval queue, no memory of what was done. | Same. | cron on a machine that stays on. |
| Dry-run previews pile up in the database until a purge. | The file grows faster. | Purge on a schedule. |
| No backup and no monitoring are built in: a run that never starts is silent. | More to lose, more to miss. | Back up `data/`; look at `logs/` daily; add a "nothing ran today" check to the schedule. |
| One log file per day, never compressed or deleted. | Bigger files. | Delete or archive old files with the purge schedule. |

## The kit itself

| Limit | At 10× the volume | Fix |
|---|---|---|
| No screen: everything runs from the command line. | More people who cannot use it. | The web page recipe, priced as its own line. |
| Only a stand-in mailbox is shipped. Every real system is an integration to write. | More integrations to maintain. | `docs/recipes/new-integration.md`; keep the list of functions short. |
| The guardrail tests are copied into each automation and can go stale. | More copies to refresh. | `skills/guardrails-evals/check_copies.sh` (run by `scripts/check_kit.sh`). |
| The `test-writer` agent is told not to read the code; nothing technical prevents it. | Same. | Read its report: it lists the files it opened. |
| The mutation proof (`tests/prove_guards.py`) covers the guards of `core/` with the tests of `tests/`, not the tests of each automation. | Same. | `scripts/check_guardrail_templates.py` covers the templates; extend if needed. |
| No eval has yet been run with a real model: the example automation is "pending live eval". | Same. | Run `/guardrails-evals classify_emails` with an API key. |
| A new project receives the example automation as a model to read. | Same. | Delete `automations/classify_emails/` once the first real automation exists. |
| Skills and agents follow the Claude Code file format of November 2026. | Same. | Re-check the official documentation if a skill stops loading. |
| Deliverable templates exist once, in English, and are written in the client's language by the model; the French glossary has 15 terms. | More documents, more wording drift. | Add terms to `skills/README.md`; reread every client document. |
