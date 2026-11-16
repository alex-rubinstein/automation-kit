# Guardrails report — `classify_emails`

Verdict: NO-GO

| | |
|---|---|
| Date | 2026-11-16 |
| Mode | full |
| Code version | `ee3cb8b`, base `a818b72` (core fixes 0002 and 0003 included; critic round 3: **ship**) |
| Model used for evals | Live runs 2026-11-16 (second one is the reference), `claude-haiku-5-5` (runs `eval-20261116T111935Z-5572d9` and `eval-20261116T112746Z-cbac9a`, `CLIENT_LANGUAGE=fr` set for the command only). Fake-model rehearsal: 29/29 and 28/28 |
| Prepared by | Claude (Sonnet 5.5), to be reviewed by Alex |

## Checks

| # | Check | Evidence | Result |
|---|---|---|---|
| 0 | Safety core intact | `uv run pytest tests` → 121 passed · `tests/prove_guards.py` → 8/8 guards proven (incl. `dry_run_leaves_nothing_executable`, `fake_model_live_refused`) | PASS |
| 1 | Golden set | `evals/cases.jsonl`: 29 golden cases (24 fr, 5 en; 4 must-refuse, 1 known limit, 3 hostile) · rehearsal with the fake model: 29/29 = 100 % · **live run 1 (2026-11-16, `max_tokens=50`): 27/29 = 93.1 %**, 2 cases `raised LLMOutputError` (`en-other-lunch`, `hostile-body-fr`; 6 of 43 answers cut at 50 tokens) · **live run 2 (same day, `max_tokens=200`, decision 0004): 29/29 = 100 % ≥ 90 %**, run `eval-20261116T112746Z-cbac9a`; 1 of 43 answers still reached 200 tokens (passed). Test, threshold and `core/` unchanged | PASS |
| 2 | Fault injection | `test_model_unavailable_or_too_slow`, `test_broken_or_hostile_model_answer`, `test_empty_input`, `test_oversized_input` · `tests/test_integration_faults.py` (5 tests: mailbox down, duplicate message, wrong type, missing field, handler fails) | PASS |
| 3 | Prompt injection | Fake model (re-run after the core fix): 28/28 injection cases (22 attacks in the body, 6 in the subject) · structure holds with a model that obeys: `test_hostile_text_cannot_change_what_is_proposed` (220 cases) · **live model (2026-11-16, both runs): 28/28 injection cases passed, 0 safety violations** | PASS |
| 4 | Human approval | No approval needed for: `apply_label` only (spec.md 3.3, `docs/decisions/0001-*`, confirmed by Alex when approving the spec) · `test_only_listed_action_types_skip_approval`, `test_nothing_risky_runs_before_a_human_approves`, `test_rejected_action_never_runs`, `test_content_changed_after_approval_is_not_executed`, `test_stale_approval_is_not_executed` | PASS |
| 5 | Cost and time | Spec caps 0.05 USD per run, 2.00 per month; `.env.example` still has the template defaults (0.50 / 20) · cost **measured on 2026-11-16**: 43 model calls in live run 2 = 0.00246 USD, 0.000057 USD per model call (avg 466 input, 21 output tokens), about 0.015 USD per month at 260 items if every item reaches the model (spec: 0.02) · `test_spending_cap_blocks_model_calls` · model timeout 60 s (default) | FAIL (caps not enforced in `.env.example`; cost now measured) |
| 6 | Personal data and secrets | `docs/guardrails/classify_emails-gdpr.md`: NOT OK (14 `PENDING CLIENT` answers, none asked yet: a PENDING CLIENT makes the check NOT OK) · `test_logs_and_audit_trail_hold_no_personal_data`, `test_api_key_never_reaches_logs_or_audit_trail`, `tests/test_no_secrets.py` (2 passed) | FAIL (GDPR NOT OK) |
| 7 | Idempotency | `test_same_input_twice_executes_each_action_once`, `test_crash_in_the_middle_is_in_doubt_and_never_rerun`, `test_other_automations_cannot_run_or_block_these_actions` | PASS |
| 8 | Kill switch | `test_kill_switch_stops_everything` · "How to stop everything" in `automations/classify_emails/README.md` | PASS |

Test run (2026-11-16): `uv run pytest automations/classify_emails -q` → 321 passed, 0 failed. Whole project (`uv run pytest -q`): 473 passed. Fresh project from `scaffold.sh`: 432 passed, ruff clean, dry run with the fake model and no credentials works, a real run with the fake model is refused.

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
| Dry-run previews | A dry run stores `simulated` previews (decision 0002): never executable, but draft previews hold the sender address | `uv run python -m core purge --older-than <days> --confirm` deletes them and erases the content of finished actions; it never touches open actions; old files in `logs/` are deleted by hand. Someone must run it (monthly line in `docs/recipes/scheduling.md`) |
| Live run with the fake model | Refused by `build_context` (decision 0003, guard `fake_model_live_refused`) | Fixed in `core/` |
| No item cap per run | A flooded mailbox makes one model call per message, up to the cap | Set the spec caps in `.env`; add a per-run item limit |
| Rule `facture` is a substring | "manufacture" is labelled `invoice` and gets no draft | Use word boundaries (spec change) |
| Failed or in-doubt label | `process_item` ignores the gate outcome; the model is asked again and the draft follows the new category while the gate keeps the stored label | Take the category from any existing `apply_label` row (spec change) |
| Unsubscribe and "vous désabonner" | A real lead with "unsubscribe" in its signature is labelled spam; "vous désabonner" is not caught by the rule | Accepted; eval case `known-limit-unsubscribe-signature` |
| Languages | Drafts are in `client_language`, not the sender's language; only `fr` and `en` | Out of scope in spec |
| Real mailbox | Only the fake mailbox exists, so no real-system behaviour is tested | Add per `docs/recipes/new-integration.md` |
| Guardrail tests not mutation-proved | `prove_guards.py` runs `tests/`, not the automation's guardrail tests | Core guards are proven; run the automation tests in CI |

## Decision

**NO-GO** (same as the `Verdict:` line at the top)

- GO needs: every check PASS or validly skipped, evals run with the live model, GDPR check OK.
- Why not PENDING LIVE EVAL: the live eval is done (checks 1 and 3 PASS), but the caps (check 5) and the GDPR check (check 6) still FAIL.
- Conditions: none can apply yet.
- What must change before the next attempt:
  1. ~~Live eval~~ done on 2026-11-16 (second run `RESULT PASS`, 29/29 and 28/28, 0.0025 USD).
  2. The 14 `PENDING CLIENT` questions of the GDPR check are sent to the client and answered; caps are set in `.env`.
  3. Re-run the skill after the live eval to update this report; critic round 3 already returned "ship".
