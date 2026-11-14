<!-- Working checklist, not legal advice. "Unknown" blocks the go decision until resolved. -->

# Personal data check — `classify_emails`

Date: 2026-11-14 · Filled by: Claude from `spec.md` (draft, to be reviewed by Alex) · Client contact for data questions: Unknown (reference automation, no client yet)

## 1. Purpose

| Question | Answer |
|---|---|
| What is this automation for, in one sentence? | Sorts the shared mailbox by putting one label on each new email and preparing a draft reply (never sent) for leads and support requests. |
| Is personal data needed for that purpose? Which? | Yes: sender address (to address the draft), subject and body (to classify). |
| Who is the data controller (normally the client)? | Unknown: the client of each mission, to be named at kickoff. |
| On what basis is the data processed? | Unknown: to be decided with the client (likely legitimate interest for answering business enquiries). |

## 2. Minimisation

| Question | Answer | Evidence |
|---|---|---|
| Which personal fields does the automation read? | `sender`, `subject`, `body`. | `spec.md`, section 5 |
| Which are sent to the AI model? Can any be removed first? | `subject` (cut to 500 characters) and `body` (cut to 10 000). The sender is never sent. Invoices and obvious spam are decided by rules with no model call. | `prompts.py`, `main.py`, `test_the_sender_is_never_sent_to_the_model` |
| Which are stored in `data/state.db`? | The sender and the sanitised subject, inside the draft payload; the label payload holds only the message id and the category. **Every dry run also stores `simulated` previews with the sender address** (new key per run; no purge command exists yet). | `spec.md`, sections 3.3 and 5 |
| Are logs free of personal data? | Yes: logs carry the message id and an error class name only. | `test_logs_and_audit_trail_hold_no_personal_data` |
| Any sensitive data (health, religion, minors, bank details)? | Unknown: depends on what customers write; the automation does not filter it. Ask the client. | — |

## 3. Retention

| Question | Answer |
|---|---|
| How long are `data/state.db` and `logs/` kept? Who deletes them? | Target 90 days (spec). Core has no purge: deletion is manual. Unknown who at the client does it. |
| How long does the AI provider keep the data sent to it? | Unknown: read the provider's current retention terms before go-live and write the result here. |
| What happens to the data when the mission ends? | Unknown: decided at handoff (delete `data/` and `logs/` or transfer them). |

## 4. Access

| Question | Answer |
|---|---|
| Who can read the database, the logs and the approval queue? | Whoever has access to the project folder and the machine. Unknown which people at the client. |
| Where does the automation run? | Unknown: not chosen yet (no schedule exists). |
| Who holds the API keys? Where are they stored? | Unknown for a client; by rule in `.env`, never in the repository (`git check-ignore .env` prints `.env`). |
| How is Alex's access removed at handoff? | See the `handoff` skill; not yet done for this automation. |

## 5. Third parties

| Service | Data it receives | Country / region | Agreement in place (DPA)? |
|---|---|---|---|
| AI model provider | Subject and body of emails that no rule decides | Unknown | Unknown |

## 6. People's rights

| Question | Answer |
|---|---|
| How is someone's data found for a request? | By sender address in the `actions` table (draft payloads); labels hold only the message id. |
| Are people told an automated tool handles their message? | Unknown: client decision. |
| Is any decision about a person fully automated? | No for outgoing text: drafts wait for approval and are never sent. A label is automatic and reversible. |

## 7. Test data

| Question | Answer | Evidence |
|---|---|---|
| Are fixtures and eval cases made of invented data only? | Yes: `.example` domains and invented names. | `fixtures/`, `evals/cases.jsonl` |
| Is any secret present in code, docs or logs? | No. | `tests/test_no_secrets.py` (2 passed), `test_api_key_never_reaches_logs_or_audit_trail` |

## Result

- [ ] No "Unknown" left above
- [x] No sensitive data identified (but see section 2, Unknown)
- Decision: **NOT OK** — 13 or more "Unknown" answers to settle with the client; reviewed by … on …
