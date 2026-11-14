# Estimation guide

## 1. Size of each automation

| Size | Build days | Typical content |
|---|---|---|
| S | 1 to 2 | One input, one decision, one or two action types, an integration that already exists |
| M | 3 to 5 | One new integration with an API, several action types, a model call with evals |
| L | 6 to 10 | Several integrations or a website without API, many rules and exceptions, a web page |

Use the middle of the range unless you can say why not. Add one size when: there is no
test account, the rules are not written anywhere, or the inputs are scanned documents.
Larger than L: split it into two automations.

## 2. Fixed lines

| Line | Days | Why |
|---|---|---|
| Project scaffold and accesses | 0.5 | Once per mission |
| Guardrails and evals | 25 % of build days | Safety tests, eval cases, report |
| Handoff | 1 | Documents, runbook, a session with the client |
| Contingency | 15 % of everything above | The unknowns of someone else's tools |

Round the total up to the nearest half day.

## 3. Price

`price = total days × day_rate` from `mission.toml`. Excluding VAT.
Maintenance option: `0.5 day × day_rate` per month unless Alex says otherwise.

## 4. Monthly running cost

For each automation:

```
model cost per month = items per month
                     × model calls per item
                     × (input tokens × input price + output tokens × output price) ÷ 1,000,000
```

- Prices: per million tokens, from `pricing.toml`. Quote the `verified_on` date.
- Tokens: about 1 token per 4 characters of English, 1 per 3 of French. A one-page
  email is about 500 tokens. Count the prompt too (often 300 to 800 tokens).
- Output tokens include the model's reasoning: allow 300 to 1,000 per call.
- **Low** = expected volume × 0.5. **High** = expected volume × 3 and the larger model.

Add: hosting (0 if it runs on the client's computer; about 5 EUR per month for a small
server), and any paid service the automation needs. Convert USD to the client's currency
with a stated rate.

## 5. Worked example

Two automations for a caterer, day rate 250 EUR.

| Line | Days |
|---|---|
| Sort incoming emails (S) | 1.5 |
| Draft replies to quote requests (M) | 4 |
| **Build** | **5.5** |
| Scaffold and accesses | 0.5 |
| Guardrails and evals (25 % × 5.5) | 1.375 |
| Handoff | 1 |
| Subtotal | 8.375 |
| Contingency (15 %) | 1.26 |
| **Total** | 9.63 → **10 days = 2,500 EUR excl. VAT** |

Running cost, drafting replies: 50 requests per month, 1 call each, 1,500 input and
800 output tokens, with a model priced 2 USD in and 10 USD out per million tokens:
50 × (1,500 × 2 + 800 × 10) ÷ 1,000,000 = 0.55 USD per month expected;
low 0.28, high (150 requests, model twice the price) 3.30. Hosting: 0 (client's computer).

Say it plainly in the proposal: "about 1 EUR per month, at most 5".
