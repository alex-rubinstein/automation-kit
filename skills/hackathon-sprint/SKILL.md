---
name: hackathon-sprint
description: Plan a 24 to 48 hour hackathon - cut the idea down to one user, one problem and one wow moment, plan the time in blocks with go/cut checkpoints, rank features with a cut plan, and write the demo script and pitch outline. Use at the start of a hackathon or timed challenge, or when the user says hackathon, sprint, demo day, or has a fixed deadline of a day or two to ship a demo.
argument-hint: "[theme] [hours available] [team size]"
---

# hackathon-sprint

## Purpose

Win the demo, not the argument: ship one thing that works on stage, safely, on time.

## When to use

At the start of a hackathon. Then again at each checkpoint to decide what to cut.

## Inputs

1. Theme and rules, judging criteria, the hard deadline (date and time).
2. Hours really available (subtract sleep and meals), team size and skills.
3. The idea, even vague. Ask for these in one message if missing.
4. Language of the pitch: set `client_language` in `mission.toml` accordingly (ask).

## Steps

1. **Cut the idea down.** Write in `docs/sprint-plan.md`: one user, one problem, one
   "wow" moment that fits in 30 seconds of demo. Then a list "explicitly not built".
   If the judges' criteria are known, map each one to something visible in the demo.
2. **Plan the time in blocks** from [templates/sprint-plan.md](templates/sprint-plan.md):
   10 % framing, 55 % build, 15 % safety and hardening, 20 % demo and pitch. Put clock
   times on each block and three checkpoints (25 %, 50 %, 75 % of the time) with a
   go/cut decision.
3. **Write the cut plan.** Rank features: MUST (the demo fails without it), SHOULD,
   COULD. State for each checkpoint what gets cut if you are late. State what is faked
   in the demo and how you will say so honestly ("this step uses sample data").
4. **Set up and build.** Point to the next commands, in order:
   `/project-scaffold` (with `mission_type = "hackathon"`), then
   `/build-automation <name>` for the MUST feature only (a short spec is still
   written first), then `/guardrails-evals <name> light`.
5. **Write the demo script** `deliverables/demo-script.md` from
   [templates/demo-script.md](templates/demo-script.md): three minutes, step by step,
   who clicks and who talks, the exact inputs, and a recorded fallback.
6. **Write the pitch outline** `deliverables/pitch.md` from
   [templates/pitch.md](templates/pitch.md): problem, demo, how it works, why it is
   safe, what comes next.
7. **At each checkpoint** (when Alex comes back): compare with the plan, apply the cut
   plan without debate, update `docs/sprint-plan.md`.

## Outputs

`docs/sprint-plan.md`, `deliverables/demo-script.md`, `deliverables/pitch.md`.

## Guardrails

The minimum that is never cut, even at 3 a.m.:

- dry run stays the default; a human approves before anything is really sent;
- the kill switch works (`uv run python -m core stop`);
- a spending cap is set for the model;
- no key in the repository (`uv run pytest tests/test_no_secrets.py -q`);
- at least the prompt-injection file and the guardrail tests of `guardrails-evals light`;
- the demo uses invented or public data only: no real person's data on a big screen.

Also: never demo a feature that was not rehearsed twice; stop adding features when the
"demo and pitch" block starts.

## Done when

- [ ] The plan names one user, one problem, one wow moment, and what is not built.
- [ ] Every block has clock times, and each checkpoint has a written cut decision.
- [ ] The demo script has exact inputs and a fallback recording planned.
- [ ] The pitch has a "why it is safe" part.
- [ ] Alex knows the next command to run.
