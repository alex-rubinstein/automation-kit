# agents/

Three helpers (Claude Code "subagents"). Each is one Markdown file: a short header
(name, when to use it, allowed tools, model) followed by its instructions.
`install.sh` makes them available in every project.

| Agent | What it does | Can it change files? | Called by |
|---|---|---|---|
| `critic` | Reviews an automation severely: ways around the action gate, weak approvals, prompt injection, secrets, cost, spec against code. Ends with "ship" or "fix first". | No (read-only) | `build-automation` step 7, or you |
| `test-writer` | Writes the tests of an automation from its `spec.md` only, never reading the code. | Only in the automation's `tests/` and `fixtures/` | `build-automation` step 3 |
| `explainer` | Explains a change or a file in plain language, in your language (French by default). | No (read-only) | `build-automation` step 8, or you |

## How to call one yourself

In Claude Code, just ask:

- "Use the critic agent on automations/qualify_leads"
- "Ask the explainer what changed since the last commit"
- "Use the test-writer agent on automations/qualify_leads/spec.md"

## Changing an agent

Edit its file. Keep the header fields (`name`, `description`, `tools`, `model`).
Give an agent the fewest tools it needs. `critic.md` Part A mirrors the gate in
`template/core/actions.py` line by line: if the gate changes, update that table too.
