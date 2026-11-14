<!-- Write this document in client_language; translate the headings.
     One row per situation. "What you see" must be what the operator really sees:
     the exact message or the visible symptom. Add rows for each integration. -->

# Runbook — what to do when something goes wrong

**First reflex when in doubt: stop everything** (*steps*), then read below.
Stopping loses nothing: actions wait and can be resumed.

## Situations

| What you see | What it probably means | What to do | If it persists |
|---|---|---|---|
| Nothing happened today | The machine was off, or the schedule did not start | *check the machine, run it by hand* | *contact* |
| "Kill switch is on" | Someone stopped everything | *find out who and why, then resume* | |
| An action is marked "in doubt" | The tool was interrupted in the middle of an action; it does not know if the action happened | *check in <system> whether it happened; if not, retry it with your name* | |
| An action is marked "failed" | The outside system refused or did not answer | *read the error, check <system>, retry with your name* | |
| "approval no longer valid" | The approval was older than 72 hours, or the content changed | *read the action again and approve again* | |
| "spending cap reached" or "budget" | The month's or the run's limit for the AI model was hit | *check the costs; raise the cap only if the volume explains it* | |
| "missing required variable" | A key is missing from the settings file | *add it; see the accesses table of the handoff document* | |
| "model call failed" several times | The AI provider is down, or the key expired | *wait an hour; check the key and its credit* | |
| The same message is proposed twice | *should not happen* | *stop everything and contact* | |
| Wrong decisions (wrong category, odd drafts) | The inputs changed, or the AI model was updated | *reject the actions; note three examples; contact* | |
| <outside system> changed its screens or its API | The integration no longer matches | *stop that automation; contact* | |

## What never to do

- Never edit the file `data/state.db` by hand.
- Never delete the folder `data/`: the tool would forget what it already did.
- Never put a key in an email or a chat message.
- Never approve an action without reading its full content.

## Useful to have ready when you call

*The date and time, the message shown, the last lines of today's file in `logs/`.*

## Contacts

| Who | For what | How | Until |
|---|---|---|---|
| | | | |
