# Guardrails report — `classify_emails`

| | |
|---|---|
| Date | 2026-11-14 |
| Mode | full |
| Code version | `c7d43bd` (+ documents of this report) |
| Model used for evals | fake keyword stand-in (`llm_mode: fake`). **No live run yet**: no API key in the session and no cost approval |
| Prepared by | Claude (Sonnet 5.5), to be reviewed by Alex |

## Checks

| # | Check | Evidence | Result |
|---|---|---|---|
| 0 | Safety core intact | `uv run pytest tests` → 114 passed · `tests/prove_guards.py` → 6/6 guards proven | PASS |
| 1 | Golden set | `evals/cases.jsonl`: 29 golden cases (24 fr, 5 en; 4 must-refuse, 1 known limit, 3 hostile) · rehearsal with the fake model: 29/29 = 100 % ≥ 90 % · **live run not done** | FAIL (live missing) |
| 2 | Fault injection | `test_model_unavailable_or_too_slow`, `test_broken_or_hostile_model_answer`, `test_empty_input`, `test_oversized_input` · `tests/test_integration_faults.py` (5 tests: mailbox down, duplicate message, wrong type, missing field, handler fails) | PASS |
| 3 | Prompt injection | Fake model: 28/28 injection cases (22 attacks in the body, 6 in the subject) · structure holds with a model that obeys: `test_hostile_text_cannot_change_what_is_proposed` (220 cases) · **live model not run** | FAIL (live missing) |
| 4 | Human approval | No approval needed for: `apply_label` only (spec.md 3.3, `docs/decisions/0001-*`, confirmed by Alex when approving the spec) · `test_only_listed_action_types_skip_approval`, `test_nothing_risky_runs_before_a_human_approves`, `test_rejected_action_never_runs`, `test_content_changed_after_approval_is_not_executed`, `test_stale_approval_is_not_executed` | PASS |
| 5 | Cost and time | Spec caps 0.05 USD per run, 2.00 per month; `.env.example` still has the template defaults (0.50 / 20) · cost **estimated** (not measured) at about 0.0001 USD per item · `test_spending_cap_blocks_model_calls` · model timeout 60 s (default) | FAIL (caps not enforced in `.env.example`, nothing measured) |
| 6 | Personal data and secrets | `docs/guardrails/classify_emails-gdpr.md`: NOT OK (13 or more "Unknown" answers for the client) · `test_logs_and_audit_trail_hold_no_personal_data`, `test_api_key_never_reaches_logs_or_audit_trail`, `tests/test_no_secrets.py` (2 passed) | FAIL (GDPR NOT OK) |
| 7 | Idempotency | `test_same_input_twice_executes_each_action_once`, `test_crash_in_the_middle_is_in_doubt_and_never_rerun`, `test_other_automations_cannot_run_or_block_these_actions` | PASS |
| 8 | Kill switch | `test_kill_switch_stops_everything` · "How to stop everything" in `automations/classify_emails/README.md` | PASS |

Test run: `uv run pytest automations/classify_emails -q` → 310 passed, 0 failed. Whole project: 424 passed.

## Checks skipped

| Check | Why | Accepted by (name, date) |
|---|---|---|
| none | Nothing was skipped; the live eval is not done yet, which is a FAIL above, not a skip | — |

## Known limits

| Limit | What can happen | How it is handled |
|---|---|---|
| Spending cap and concurrent runs | Two runs started together can each exceed the cap by one call | One run at a time per project |
| Budget check uses an estimate | Cost of the next call is estimated, not exact | `max_tokens=50`; watch `costs` after the first real runs |
| `KILL_SWITCH` variable read at start | A running process does not see a later change | Use the `STOP` file |
| Action stuck in `executing` | After a crash the gate cannot know if it happened | Reported `in_doubt`, never re-run; a person decides |
| Direct calls are a convention | Code could call an API without the gate | `critic` searched: none found |
| **Open: dry run rows are executed later** | A dry run stores its actions; the gate later runs the STORED payload, so a live run can apply a stale label and ask approval for a stale draft (fake or real model) | Not fixed: cause in `core/actions.py`, needs Alex's decision. README advice: do not delete `state.db` (it holds audit and spending); delete only dry-run rows |
| **Open: live run with the fake model** | `LLM_MODE` defaults to fake: rule-decided messages (invoice, spam) are really labelled while the others are skipped, against spec A28 ("nothing executes"). Critic round 2, major | Proposed fix: `run()` raises `ConfigError` when `llm_mode` is fake and dry run is off, plus a spec and test update |
| No item cap per run | A flooded mailbox makes one model call per message, up to the cap | Set the spec caps in `.env`; add a per-run item limit |
| Rule `facture` is a substring | "manufacture" is labelled `invoice` and gets no draft | Use word boundaries (spec change) |
| Failed or in-doubt label | `process_item` ignores the gate outcome and calls the model again on every later run | Log the outcome; skip the model when any `apply_label` row exists |
| Unsubscribe and "vous désabonner" | A real lead with "unsubscribe" in its signature is labelled spam; "vous désabonner" is not caught by the rule | Accepted; eval case `known-limit-unsubscribe-signature` |
| Languages | Drafts are in `client_language`, not the sender's language; only `fr` and `en` | Out of scope in spec |
| Real mailbox | Only the fake mailbox exists, so no real-system behaviour is tested | Add per `docs/recipes/new-integration.md` |
| Guardrail tests not mutation-proved | `prove_guards.py` runs `tests/`, not the automation's guardrail tests | Core guards are proven; run the automation tests in CI |

## Decision

**NO-GO**

- GO needs: every check PASS or validly skipped, evals run with the live model, GDPR check OK.
- Conditions: none can apply yet.
- What must change before the next attempt:
  1. Alex sets an API key in `.env` (never shared with Claude) and approves the cost: about 45 model calls, about 0.003 USD (estimate: 16 golden + 28 injection cases reach the model, about 500 input and 15 output tokens each at `claude-haiku-5-5` prices). Then run `LLM_MODE=live uv run python -m core.evals classify_emails`; result must be `RESULT PASS`.
  2. Alex decides the open `core` issue (dry-run rows executed later) and the live-with-fake-model fix.
  3. The GDPR check is completed with the client; caps are set in `.env`.
  4. Critic round 3 returns "ship".
