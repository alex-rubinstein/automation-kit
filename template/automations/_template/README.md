# _template/ — the starting point of every automation

Copied by the `build-automation` skill to `automations/<name>/`. Not an automation
itself: the command line ignores folders that start with `_`.

| Path | What to do with it |
|---|---|
| `main.py` | Fill in the four names of the contract (`ACTION_TYPES`, `process_item`, `handlers`, `run`). |
| `prompts.py` | Keep it only if the AI model is used: prompt texts, answer schemas, texts per language. Delete it otherwise. |
| `tests/` | `test_spec.py` comes from the spec; guardrail tests come from `/guardrails-evals`. |
| `evals/` | `cases.jsonl` and the injection files. |
| `fixtures/` | Invented sample inputs. Never real client data. |

The `spec.md` is not here: the skill copies it from its own `templates/spec.md`.
Rules and the contract: `automations/README.md` and `core/README.md`.
