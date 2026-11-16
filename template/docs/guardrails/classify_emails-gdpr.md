<!-- Working checklist, not legal advice. A question the client has not answered yet is written
     "PENDING CLIENT: <question> - asked on <date>" and blocks the go decision until it is answered. -->

# Personal data check — `classify_emails`

Date: 2026-11-16 · Filled by: Claude from `spec.md` (draft, to be reviewed by Alex) · Client contact for data questions: PENDING CLIENT: Who is the client's contact for data questions? - asked on not yet (reference automation, no client yet)

## 1. Purpose

| Question | Answer |
|---|---|
| What is this automation for, in one sentence? | Sorts the shared mailbox by putting one label on each new email and preparing a draft reply (never sent) for leads and support requests. |
| Is personal data needed for that purpose? Which? | Yes: sender address (to address the draft), subject and body (to classify). |
| Who is the data controller (normally the client)? | PENDING CLIENT: Who is the data controller? (normally the client of each mission, named at kickoff) - asked on not yet |
| On what basis is the data processed? | PENDING CLIENT: On what basis is the data processed? (likely legitimate interest for answering business enquiries, to be decided with the client) - asked on not yet |

## 2. Minimisation

| Question | Answer | Evidence |
|---|---|---|
| Which personal fields does the automation read? | `sender`, `subject`, `body`. | `spec.md`, section 5 |
| Which are sent to the AI model? Can any be removed first? | `subject` (cut to 500 characters) and `body` (cut to 10 000). The sender is never sent. Invoices and obvious spam are decided by rules with no model call. | `prompts.py`, `main.py`, `test_the_sender_is_never_sent_to_the_model` |
| Which are stored in `data/state.db`? | The sender and the sanitised subject, inside the draft payload; the label payload holds only the message id and the category. **Every dry run also stores `simulated` previews with the sender address** (new key per run); `uv run python -m core purge --older-than <days> --confirm` deletes them. | `spec.md`, sections 3.3 and 5 |
| Are logs free of personal data? | Yes: logs carry the message id and an error class name only. | `test_logs_and_audit_trail_hold_no_personal_data` |
| Any sensitive data (health, religion, minors, bank details)? | PENDING CLIENT: Do customers' emails to this mailbox contain sensitive data (health, religion, minors, bank details)? The automation does not filter it. - asked on not yet | — |

## 3. Retention

| Question | Answer |
|---|---|
| How long are `data/state.db` and `logs/` kept? Who deletes them, and how? | Target 90 days (spec). `uv run python -m core purge --older-than 90 --confirm` deletes dry-run previews and erases the content of finished actions (`executed`, `rejected`) older than that; without `--confirm` it only counts. Old files in `logs/` are deleted by hand. PENDING CLIENT: Is 90 days the retention the client wants? - asked on not yet |
| Who runs `purge`, and how often? | PENDING CLIENT: Who at the client runs the purge (or is a monthly schedule set up for it, see `docs/recipes/scheduling.md`), and who deletes old files in `logs/`? - asked on not yet |
| Are there old actions still waiting for a decision? | Not applicable yet: no real run. `purge` never touches actions still open (`pending`, `approved`, `ready`, `failed`, `executing`): they must be rejected or handled first, then purge again. |
| How long does the AI provider keep the data sent to it? | PENDING CLIENT: What retention terms of the AI provider does the client accept? (Alex reads the provider's current terms before go-live and writes the result here) - asked on not yet |
| What happens to the data when the mission ends? | PENDING CLIENT: At the end of the mission, are `data/` and `logs/` deleted or transferred to the client? (decided at handoff) - asked on not yet |

## 4. Access

| Question | Answer |
|---|---|
| Who can read the database, the logs and the approval queue? | Whoever has access to the project folder and the machine. PENDING CLIENT: Which people at the client may have that access? - asked on not yet |
| Where does the automation run? | PENDING CLIENT: On which machine, and in which country, will the automation run? (no schedule exists yet) - asked on not yet |
| Who holds the API keys? Where are they stored? | By rule in `.env`, never in the repository (`git check-ignore .env` prints `.env`). PENDING CLIENT: Who at the client holds the API keys? - asked on not yet |
| How is Alex's access removed at handoff? | See the `handoff` skill; not yet done for this automation. |

## 5. Third parties

| Service | Data it receives | Country / region | Agreement in place (DPA)? |
|---|---|---|---|
| AI model provider | Subject and body of emails that no rule decides | PENDING CLIENT: In which country or region is the data processed? - asked on not yet | PENDING CLIENT: Is a data processing agreement (DPA) with the provider in place? - asked on not yet |

## 6. People's rights

| Question | Answer |
|---|---|
| How is someone's data found for a request? | By sender address in the `actions` table (draft payloads); labels hold only the message id. Finished actions older than the purge limit no longer hold the address. |
| Are people told an automated tool handles their message? | PENDING CLIENT: Are people told that an automated tool handles their message? (client decision) - asked on not yet |
| Is any decision about a person fully automated? | No for outgoing text: drafts wait for approval and are never sent. A label is automatic and reversible. |

## 7. Test data

| Question | Answer | Evidence |
|---|---|---|
| Are fixtures and eval cases made of invented data only? | Yes: `.example` domains and invented names. | `fixtures/`, `evals/cases.jsonl` |
| Is any secret present in code, docs or logs? | No. | `tests/test_no_secrets.py` (2 passed), `test_api_key_never_reaches_logs_or_audit_trail` |

## Result

- [ ] No "PENDING CLIENT" left above (14 are open: each one is a question to send to the client)
- [ ] No sensitive data identified (open: see section 2, PENDING CLIENT)
- Decision: **NOT OK** — any PENDING CLIENT makes the check NOT OK; reviewed by … on …
