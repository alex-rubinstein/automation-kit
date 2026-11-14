# classify_emails

Reads the new emails of a shared mailbox, puts one label on each (`classified/lead`,
`support`, `invoice`, `spam` or `other`) and prepares a **draft** reply for leads and
support requests. The exact contract is `spec.md`.

## What it never does

- It never sends an email, and never deletes, moves or archives one.
- It never copies a word of the incoming email into a draft body.
- It never runs when `client_language` in `mission.toml` is empty or not `fr` / `en`.

## How a message is decided

1. Invoices and obvious spam are decided by simple rules, with no AI call
   (`invoice` / `facture` in the subject, `noreply` or `newsletter` senders, "unsubscribe").
2. Everything else goes to the AI model, which can only answer with one of the five words.
3. A message already labelled in an earlier real run is not sent to the model again.

## What waits for a human

| Action | Approval | Why |
|---|---|---|
| `apply_label` | no | Internal to the mailbox and removable in one click |
| `create_draft_reply` | **yes** | The text may later be sent to a third party |

```bash
uv run python -m core run classify_emails      # dry run: shows what it would do
uv run python -m core approvals list           # drafts waiting for you
```

The language of summaries and drafts is `client_language` in `mission.toml`
(no default: an empty value stops the run with a message naming the setting).
The sample mailbox is `fixtures/inbox/` (invented messages); only a fake mailbox exists.
Without credentials the dry run uses a crude keyword stand-in for the model and logs
"fake model in use: decisions are not real".

## Cost

About 0.0001 USD per message that reaches the model (model `claude-haiku-5-5`),
about 0.02 USD a month for 260 messages. The spec asks for caps of 0.05 USD per run and
2.00 USD per month: set `LLM_BUDGET_PER_RUN_USD` and `LLM_BUDGET_PER_MONTH_USD` in `.env`
(the template defaults are higher).

## Known limits

- The `unsubscribe` rule labels a real lead as spam if its signature contains that word
  (accepted; eval case `known-limit-unsubscribe-signature`).
- **Open, needs a decision:** a dry run stores its actions in the same database, and the gate
  later runs the STORED payload. After a dry run with the fake model, a live run of the same
  message can apply the fake model's label and ask for approval of its draft. Clear the
  database of dry-run rows before the first live run until this is fixed in `core/`.
- The draft summary shows the message id, not the recipient or the subject; the full
  content is in `approvals list`.
- One message file without `id`, `sender`, `subject` or `body` makes the fake mailbox
  refuse the whole run (an empty `sender` is skipped instead).
- The sender check is basic: it accepts `<`, `>` and a domain without a dot.
- Drafts are written in `client_language`, not in the language of the incoming email.
