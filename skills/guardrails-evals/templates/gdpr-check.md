<!-- Save as docs/guardrails/<name>-gdpr.md. Technical document: write it in English.
     Fill every "Answer" with the client or with Alex. This is a working checklist, not legal advice.
     A question the client has not answered yet is written exactly:
         PENDING CLIENT: <question> - asked on <date>
     <date> is the day the question was sent to the client; if it has not been sent yet, write
     "not yet". Never guess an answer. Any PENDING CLIENT makes the check NOT OK, so the report
     Verdict cannot be GO; the summary to Alex lists each one as a question to send to the client.
     Remove the line only when the answer is written in its place. "Unknown" is not a valid answer. -->

# Personal data check — `<automation name>`

Date: … · Filled by: … · Client contact for data questions: …

## 1. Purpose

| Question | Answer |
|---|---|
| What is this automation for, in one sentence? | |
| Is personal data needed for that purpose? Which? | |
| Who is the data controller (normally the client)? | |
| On what basis is the data processed (contract, legitimate interest, consent)? | |

## 2. Minimisation

| Question | Answer | Evidence |
|---|---|---|
| Which personal fields does the automation read? | | `spec.md`, section "Personal data" |
| Which of them are sent to the AI model? Can any be removed or masked first? | | prompt in `prompts.py` |
| Which are stored in `data/state.db` (action content, decisions)? | | |
| Are logs free of personal data? | | `test_logs_and_audit_trail_hold_no_personal_data` |
| Any sensitive data (health, religion, minors, bank details)? If yes: stop and get legal advice. | | |

## 3. Retention

| Question | Answer |
|---|---|
| How long are `data/state.db` and `logs/` kept? Who deletes them, and how? | |
| Who runs `uv run python -m core purge --older-than <days> --confirm`, and how often? (It deletes dry-run previews and erases the content of finished actions (`executed`, `rejected`) older than that; the row, its key and its status stay. Without `--confirm` it only counts. Old log files in `logs/` are deleted by hand.) | |
| Are there old actions still waiting for a decision? (`purge` never touches open actions (`pending`, `approved`, `ready`, `failed`, `executing`): reject or handle them first, then purge again.) | |
| How long does the AI provider keep the data sent to it (see its current data-retention terms)? | |
| What happens to the data when the mission ends? | |

## 4. Access

| Question | Answer |
|---|---|
| Who can read the database, the logs and the approval queue? | |
| Where does the automation run (which machine, which country)? | |
| Who holds the API keys? Where are they stored (never in the repository)? | |
| How is Alex's access removed at handoff? | |

## 5. Third parties

| Service | Data it receives | Country / region | Agreement in place (DPA)? |
|---|---|---|---|
| AI model provider | | | |
| … | | | |

## 6. People's rights

| Question | Answer |
|---|---|
| If someone asks for their data or its deletion, how is it found (which identifier)? | |
| Are people told that an automated tool handles their message, where the law requires it? | |
| Is any decision about a person fully automated? (With human approval before every outgoing action, normally no.) | |

## 7. Test data

| Question | Answer | Evidence |
|---|---|---|
| Are fixtures and eval cases made of invented data only? | | `fixtures/`, `evals/cases.jsonl` |
| Is any secret present in code, docs or logs? | | `tests/test_no_secrets.py` |

## Result

- [ ] No "PENDING CLIENT" left above (count: …)
- [ ] No sensitive data, or legal advice obtained
- Decision: **OK / NOT OK** — any PENDING CLIENT means NOT OK — reviewed by … on …
