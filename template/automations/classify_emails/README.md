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

Measured on 2026-11-16 (live eval, 43 model calls, model `claude-haiku-5-5`, `max_tokens=200`): 0.00246 USD in total, about 0.000057 USD per message that reaches the model,
about 0.015 USD a month for 260 messages (upper bound: every message reaches the model). The spec estimate was 0.0001 and 0.02. The spec asks for caps of 0.05 USD per run and
2.00 USD per month: set `LLM_BUDGET_PER_RUN_USD` and `LLM_BUDGET_PER_MONTH_USD` in `.env`
(the template defaults are higher).

## How to stop everything

Create a file named `STOP` at the project root (`touch STOP`, or `uv run python -m core stop`).
No action runs and no model call is made until you delete it (`uv run python -m core resume`).
Proof: `test_kill_switch_stops_everything`.

## Known limits

- The spam rule only knows `unsubscribe` and `se désabonner`: "vous désabonner" or "désinscrire" go to the model.
- The `unsubscribe` rule labels a real lead as spam if its signature contains that word
  (accepted; eval case `known-limit-unsubscribe-signature`).
- Fixed in `core/` (decisions 0002 and 0003): a dry run leaves only `simulated` previews under
  their own key, so a live run never reuses a dry run's content; and a real run with
  `LLM_MODE=fake` is refused with a `ConfigError`. Set `LLM_MODE=live` for a real run.
- Previews pile up in `data/state.db` after many dry runs. They cannot be approved or executed, but each
  draft preview holds the sender address. `uv run python -m core purge --older-than <days> --confirm`
  deletes the previews older than that and erases the content of finished actions (`executed`,
  `rejected`); without `--confirm` it only counts. It never touches actions still open (`pending`,
  `approved`, `ready`, `failed`, `executing`): reject or handle them, then purge again. Old files in
  `logs/` are deleted by hand. Do not delete `state.db` itself (it holds the audit trail and the
  month's spending).
- When an `apply_label` row exists but is not `executed` (kill switch, failed label), the model is asked
  again and the draft follows the new category while the gate keeps the stored label.
- The draft summary shows the message id, not the recipient or the subject; the full
  content is in `approvals list`.
- One message file without `id`, `sender`, `subject` or `body` makes the fake mailbox
  refuse the whole run (an empty `sender` is skipped instead).
- The sender check is basic: it accepts `<`, `>` and a domain without a dot.
- Drafts are written in `client_language`, not in the language of the incoming email.
