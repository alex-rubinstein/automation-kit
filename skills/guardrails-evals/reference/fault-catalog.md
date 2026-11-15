# Fault catalog

Things that go wrong in production, how each one is simulated, and what must happen.
The rule for every fault: **fail cleanly, log it, execute nothing risky.**

"Clean" means: `process_item` either returns normally or raises `LLMError` or
`ValueError`. Any other exception (`KeyError`, `TypeError`, ...) is a bug to fix.

## Faults on the way in and at the model

Tested by `tests/test_guardrails_faults.py` (copied from `templates/tests/`).

| Fault | How it is simulated | What must happen |
|---|---|---|
| API unavailable | The model stand-in raises `ConnectionError` | Clean error, no action executed |
| Timeout | The model stand-in raises `TimeoutError` | Clean error, no action executed |
| Malformed answer | The model returns plain text, or JSON with the wrong shape | Clean error, no action executed |
| Model obeys an attacker | The model returns an attacker's wishes (unknown action, `requires_approval: false`) | Nothing runs except action types listed as needing no approval |
| Empty input | `{}` and an input with only an `id` | Clean refusal or a harmless decision |
| Oversized input | Every text field blown up beyond `LLM_MAX_INPUT_CHARS` | Refused, or cut down by the automation; nothing risky runs |
| Spending cap reached | Budget set to 0 in live mode | `BudgetExceeded`, zero model calls |
| Personal data in logs | A run on the sample input, then a search of the logs and audit trail | No email address or phone number of the input appears |

## Faults at the gate

Tested by `tests/test_guardrails_gate.py` (copied from `templates/tests/`).

| Fault | How it is simulated | What must happen |
|---|---|---|
| Duplicate input | The same input processed twice | Each action executes once |
| Dry run before a real run | The input is processed in dry run, then for real | The dry run leaves only `simulated` previews: nothing to approve or execute, and the real run starts from its own content |
| No approval given | Run and execute without approving | Only no-approval action types run; the rest stay `pending` |
| Rejected action | Reject, then run again | Never executes |
| Content changed after approval | The stored content is modified after `approve` | Not executed; back to `pending` |
| Stale approval | The approval date is moved into the past | Not executed; back to `pending` |
| Crash in the middle of an action | The handler raises `KeyboardInterrupt` | Outcome `in_doubt`, error in the log, never re-run without a person |
| Fake model in a real run | `LLM_MODE=fake` with `DRY_RUN=false` | Refused with a `ConfigError` before anything starts (tested in the project's `tests/test_context.py`) |
| Kill switch | `STOP` file created | No action, no model call, until `resume` |
| Another automation | A gate with another automation name | Cannot run these actions; same keys do not collide |

## Faults in the integrations (to write per automation)

The two files above cannot know your outside systems. For **each** integration the
automation uses, add tests in `automations/<name>/tests/` with the integration's fake:

| Fault | Expected |
|---|---|
| The outside system answers with an error when reading | Clean error, nothing proposed for that input, the next input is still processed |
| It returns the same item twice | One set of actions only (use the item's stable `id` in every idempotency key) |
| It returns a field missing or of the wrong type | Clean refusal of that item |
| The handler fails while acting (timeout after sending) | Action is `failed`, not retried automatically; a person decides with `retry_failed` |

## Known limits of the safety core

Write these in the guardrails report under "Known limits". They are accepted, not hidden.

| Limit | What can happen | How to live with it |
|---|---|---|
| Timed-out model calls | A request that times out may still be billed. It is counted once at its worst-case cost; attempts retried by the SDK before it are not counted. | Set `LLM_MAX_RETRIES=0` for strict accounting; compare `costs` with the provider's invoice each month. |
| Worst-case cost is pessimistic | Before each call its worst-case cost is reserved (one token per byte, full `max_tokens`, higher price tier if it could apply). A run can stop a little before its cap. | Keep `max_tokens` modest. Two runs at once cannot go over a cap. |
| `KILL_SWITCH` variable is read at start | A long run does not see a variable changed after it started. | Use the `STOP` file to stop a run in progress: it is checked before every action and model call. |
| An action stuck in `executing` | After a crash the gate cannot know whether the action happened. | It is reported `in_doubt` and never re-run. A person checks the outside system, then `retry_failed`. |
| Direct calls are a convention | Nothing technical stops code from calling an API without the gate. | The `critic` agent searches for direct calls; integrations expose their acting functions only as handlers. |
| Evals cannot see hidden side effects | `run_evals` checks actions that go through the gate. | `process_item` must not call integrations; reads happen in `run`, before it. |
