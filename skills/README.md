# skills/

Seven skills, one per moment of a mission. A skill is a folder with a `SKILL.md`
(the instructions Claude follows) and, next to it, `reference/` (longer guidance) and
`templates/` (skeletons of the files it produces). `install.sh` makes them available
in every project; type `/` in Claude Code to see them.

| Skill | When | What you get |
|---|---|---|
| `mission-kickoff` | first contact with a client | interview guide, then a one-page diagnostic with scored processes |
| `scope-and-quote` | after the diagnostic | a scoped, priced proposal with monthly running costs |
| `project-scaffold` | when the build starts | a working, tested project folder |
| `build-automation` | once per automation | spec, tests, code, dry run, review, documentation |
| `guardrails-evals` | before anything runs live | safety tests, evals, a report ending in GO or NO-GO |
| `handoff` | end of the mission | client guide, runbook, accesses, costs, maintenance offer |
| `hackathon-sprint` | start of a hackathon | time plan, cut plan, demo script, pitch |

## The two sequences

- **Freelance mission:** `mission-kickoff` → `scope-and-quote` → `project-scaffold` →
  `build-automation` (once per automation) → `guardrails-evals` → `handoff`
- **Hackathon:** `hackathon-sprint` → `project-scaffold` → `build-automation` →
  `guardrails-evals light`

## Rules every skill follows

- It reads `mission.toml` first, and asks for `client_language` if it is empty.
- Documents for the client go to `deliverables/`, in the client's language. Explanations
  to Alex are in `owner_language`. Code and technical documents stay in English.
- It never reads `.env`, never goes live, never approves an action, never invents a
  client fact (unknowns are written as "Assumption:").
- `SKILL.md` always has the same sections: Purpose, When to use, Inputs, Steps, Outputs,
  Guardrails, Done when. It stays under 200 lines.

## Templates are written once, in English

Each template is a skeleton: headings and one line of guidance per section. The skill
writes the real document directly in the client's language and translates the headings.
There is one template to maintain, not one per language.

## French glossary

Use these words in French documents, always the same ones.

| English | French |
|---|---|
| automation | automatisation |
| dry run | mode simulation |
| live run | exécution réelle |
| approval queue | file de validation |
| human approval | validation humaine |
| kill switch | interrupteur d'arrêt |
| guardrails | garde-fous |
| eval, golden set | évaluation, jeu de cas de référence |
| prompt injection | injection de prompt (instructions malveillantes cachées dans un contenu) |
| spending cap | plafond de dépense |
| audit log | journal d'audit |
| idempotency | idempotence (relancer deux fois n'agit qu'une fois) |
| handoff | remise au client |
| runbook | guide de dépannage |
| scope, out of scope | périmètre, hors périmètre |

## Changing a skill

Edit its `SKILL.md` or the files beside it, then run `scripts/check_kit.sh`. With the
default install (links), the change applies in every project at once.
