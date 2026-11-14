---
name: mission-kickoff
description: Start a freelance automation mission - prepare the discovery interview, list the client's processes, score each one for automation (value, feasibility, risk, dependencies) and write a one-page diagnostic in the client's language. Use at the very beginning of a mission, when the user mentions a new client, a discovery call, call notes or a transcript to analyse, or asks which processes are worth automating.
argument-hint: "[client name] [notes or transcript, if any]"
---

# mission-kickoff

## Purpose

Turn a first conversation with a client into a ranked list of processes worth
automating and a one-page diagnostic the client can read in five minutes.

## When to use

- Before the discovery call: to get an interview guide.
- After the call: to turn notes or a transcript into the diagnostic.

## Inputs

1. Client name, sector, size (ask if missing).
2. `client_language` (`fr` or `en`). Ask for it **first** if `mission.toml` does not
   exist or the field is empty.
3. Notes or a transcript of the call, if it already happened.

## Steps

1. **Create the mission folder if needed.** In the folder Alex names (warn if it is
   inside iCloud or Dropbox: suggest `~/Projects/<client>`), create `mission.toml` with
   the client name, `client_language`, `owner_language = "fr"`, `mission_type =
   "freelance"`, and the `[pricing]` block (`day_rate = 250`, `currency = "EUR"`), plus
   the folders `deliverables/` and `docs/`. Do not create anything else: the code
   structure comes later with `/project-scaffold`.
2. **No notes yet?** Write `docs/interview-guide.md` in `owner_language` from
   [reference/discovery-questions.md](reference/discovery-questions.md), adapted to the
   client's sector (keep about 20 questions for 45 minutes). Tell Alex to come back with
   his notes. Stop here.
3. **List the processes.** From the notes, write one line per process in
   `docs/discovery-notes.md` (owner language): name, who does it, how often, volume,
   minutes per occurrence, tools used, inputs, outputs, what an error costs. Write
   "Assumption:" before any figure the client did not give. Use roles, not people's names.
4. **Score each process** with [reference/scoring-grid.md](reference/scoring-grid.md):
   Value, Feasibility and Risk from 1 to 5, each with a one-line reason, and the list
   of dependencies (accesses, people, other processes).
   Priority = Value + Feasibility − Risk.
5. **Choose.** Rank by priority. Mark the top three. Mark one **quick win**: the highest
   priority among processes that fit in 2 days or less. Flag "needs legal check" on any
   process touching payments, health, HR decisions, minors, or contacting people who did
   not ask to be contacted.
6. **Write the diagnostic** `deliverables/01-diagnostic.md` from
   [templates/diagnostic.md](templates/diagnostic.md), in `client_language`. One page.
7. **Tell Alex** in `owner_language`: the top three with the reason, the quick win, the
   assumptions he must confirm with the client, the open questions. Next step:
   `/scope-and-quote`.

## Outputs

- `mission.toml`, `deliverables/`, `docs/` (if they did not exist)
- `docs/interview-guide.md` (before the call) or `docs/discovery-notes.md` (after)
- `deliverables/01-diagnostic.md`

## Guardrails

- Never invent a figure. Time and money numbers come from the client or carry "Assumption:".
- Never promise a result in the diagnostic: it describes opportunities, not commitments.
- Keep personal data out of the notes where a role is enough.
- Do not read `.env` or any credentials the client may have shared; ask Alex to store
  them himself.
- Do not start designing or coding: this skill ends with a document.

## Done when

- [ ] `mission.toml` exists and `client_language` is set.
- [ ] At least four processes are listed, each with three scores and three reasons.
- [ ] The diagnostic fits on one page, is in the client's language, names a top three
      and a quick win, and lists open questions.
- [ ] Every assumption is marked, and Alex has the list of what to confirm.
