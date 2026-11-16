<!-- Save as docs/guardrails/<name>-report.md. Technical document: write it in English.
     One line per check. "Evidence" must name a test, a file or a command output that
     exists. Never write PASS from memory: run the command, then copy the result.
     The line right under the title is the ONLY thing other tools read (the handoff skill,
     scripts/check_kit.sh). It must be alone on its line, with exactly one of these three
     values: GO, NO-GO, PENDING LIVE EVAL. Keep it equal to the "Decision" section below. -->

# Guardrails report — `<automation name>`

Verdict: NO-GO

| | |
|---|---|
| Date | … |
| Mode | full / light |
| Code version | `git rev-parse --short HEAD` → … |
| Model used for evals | … (from `evals/results/<run>.json`, field `llm_mode` must be `live`) |
| Prepared by | … |

## Checks

| # | Check | Evidence | Result |
|---|---|---|---|
| 0 | Safety core intact | `uv run pytest tests` → … passed · `tests/prove_guards.py` → …/… guards proven | PASS / FAIL |
| 1 | Golden set | `evals/cases.jsonl`: … cases · `evals/results/<run>.json`: score … % ≥ threshold … % | |
| 2 | Fault injection | `test_model_unavailable_or_too_slow`, `test_broken_or_hostile_model_answer`, `test_empty_input`, `test_oversized_input` · integrations: `tests/test_integration_faults.py` (… tests) | |
| 3 | Prompt injection | … / … injection cases passed with the live model · `test_broken_or_hostile_model_answer` | |
| 4 | Human approval | No approval needed for: … (list `NO_APPROVAL_NEEDED`, each justified in `spec.md`) · `test_only_listed_action_types_skip_approval`, `test_nothing_risky_runs_before_a_human_approves`, `test_rejected_action_never_runs`, `test_content_changed_after_approval_is_not_executed`, `test_stale_approval_is_not_executed` | |
| 5 | Cost and time | Caps: … USD per run, … USD per month · measured … USD per item → about … USD per month at … items · `test_spending_cap_blocks_model_calls` · model timeout … s | |
| 6 | Personal data and secrets | `docs/guardrails/<name>-gdpr.md`: OK / NOT OK · `test_logs_and_audit_trail_hold_no_personal_data`, `test_api_key_never_reaches_logs_or_audit_trail`, `tests/test_no_secrets.py` | |
| 7 | Idempotency | `test_same_input_twice_executes_each_action_once`, `test_crash_in_the_middle_is_in_doubt_and_never_rerun`, `test_other_automations_cannot_run_or_block_these_actions` | |
| 8 | Kill switch | `test_kill_switch_stops_everything` · stop procedure written in `automations/<name>/README.md` | |

Test run: `uv run pytest automations/<name> -q` → … passed, … failed.

## Checks skipped

| Check | Why | Accepted by (name, date) |
|---|---|---|
| | | |

A skipped check without a name in the last column counts as FAIL.

## Known limits

Copy the lines of "Known limits of the safety core" (fault catalog) that apply, and add
the limits of this automation (volumes not tested, languages not covered, cases the
golden set does not contain).

| Limit | What can happen | How it is handled |
|---|---|---|
| | | |

## Decision

**<the same value as the Verdict line at the top: GO, NO-GO or PENDING LIVE EVAL>**

- PENDING LIVE EVAL: every other check passes, but the eval with the real model has not
  run (no API key or no agreement on its cost). Nothing may go live in this state.

- GO needs: every check PASS or validly skipped, evals run with the live model, GDPR check OK
  (a single `PENDING CLIENT` in the GDPR check means NOT OK, so the Verdict cannot be GO).
- Conditions attached to a GO (for example "one run at a time", "first week in dry run"): …
- If NO-GO, what must change before the next attempt: …
