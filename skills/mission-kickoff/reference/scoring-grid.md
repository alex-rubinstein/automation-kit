# Scoring grid

Score each process on three scales from 1 to 5. Write one line of reason per score.
**Priority = Value + Feasibility − Risk** (from −3 to 9). Tie: fewer dependencies wins.

## Value — what the client gains each month

Convert time to money with the cost of the person doing the task (ask; otherwise
"Assumption: 30 EUR per hour").

| Score | Time or money saved per month | Or |
|---|---|---|
| 1 | under 2 hours, under 100 EUR | a comfort improvement |
| 2 | 2 to 5 hours, 100 to 250 EUR | |
| 3 | 5 to 10 hours, 250 to 500 EUR | fewer errors visible to customers |
| 4 | 10 to 20 hours, 500 to 1,000 EUR | removes a paid tool |
| 5 | over 20 hours, over 1,000 EUR | unlocks revenue the client cannot handle today |

## Feasibility — how sure we are it can be built simply

| Score | Meaning |
|---|---|
| 1 | No API, no export, rules live in one person's head, inputs change all the time |
| 2 | Website only (browser automation), or rules with many exceptions |
| 3 | Export files or a limited API; rules mostly clear; some manual cases remain |
| 4 | Good API or clean files; clear rules; examples available |
| 5 | All of the above, and a similar automation already exists in the kit |

Lower the score by one if no test data or test account can be obtained.

## Risk — what happens when it goes wrong

| Score | Meaning |
|---|---|
| 1 | Internal only, reversible in one click (a label, a draft, a report) |
| 2 | Internal data is changed; a mistake is found and fixed within a day |
| 3 | Customers or suppliers see the result (an email, a message); a human approves each one |
| 4 | Money moves, stock or prices change, or personal data of many people is processed |
| 5 | Legal exposure: health, HR decisions, minors, contacting people without consent, regulated sector |

A risk of 4 or 5 does not forbid the project. It means: human approval on every action,
a legal check before building, and a higher price for guardrails.

## Dependencies — not scored, listed

Write what must be true before work can start: an access to obtain, a person who must
give time, another process that must be automated first, a contract to check.

## Worked example

"Reply to quote requests received by email" — café-caterer, 12 requests per week,
20 minutes each, done by the manager.

| Scale | Score | Reason |
|---|---|---|
| Value | 4 | 12 × 20 min × 4.3 weeks = 17 hours per month, and faster replies win orders |
| Feasibility | 4 | Mailbox with API access; prices in a spreadsheet; past replies as examples |
| Risk | 3 | The customer sees the reply; the manager approves each draft |
| Dependencies | — | Mailbox access; price list kept up to date; manager available 10 minutes a day |

Priority = 4 + 4 − 3 = **5**. Size about 4 days, so not a quick win.
