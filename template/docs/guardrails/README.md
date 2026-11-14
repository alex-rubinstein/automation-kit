# docs/guardrails/

Proof that each automation is safe to switch on. Written by the `guardrails-evals` skill.

| File | Content |
|---|---|
| `<name>-report.md` | One line per safety check, with the test or file that proves it, the known limits, and the decision: GO or NO-GO |
| `<name>-gdpr.md` | The personal-data check: purpose, minimisation, retention, access |

An automation without a report ending in GO must not run live.
Re-run the skill after any change to the automation's code, prompts or action types.
