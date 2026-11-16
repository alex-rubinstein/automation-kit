<!-- Write this document in client_language; translate the headings.
     Reader: the person who will run the tool, not a programmer. Short sentences.
     Never write the value of a key or a password: only its name and where it is kept. -->

# Handoff — <project name>

<date> · <client name> · prepared by Alex <family name>

## In one minute

*What was built, in three sentences. Where it runs. Who looks after it day to day.*

## What each automation does

*One block per automation.*

### <Name in the client's words>

- **What it does:** *plain description.*
- **What it never does without you:** *the actions that wait for approval.*
- **What it never does at all:** *the exclusions.*
- **When it runs:** *schedule.*

## Your daily routine (about … minutes)

1. *Open …, look at what is waiting for approval.*
2. *Approve or reject each line. Read the full content, not only the title.*
3. *What to check once a week.*

*An approval older than 72 hours must be given again: this is deliberate.*

## How to stop everything

*The exact steps, first on the page for a reason. How to start again.*

## How to start, re-run and check

| I want to | What to do |
|---|---|
| see what it would do, without doing it | |
| run it now | |
| see what waits for me | |
| see what was done and when | |
| see how much the AI model cost this month | |

## Accesses and keys

| Access or key (name) | What it allows | Kept where | Owner | How to renew or revoke |
|---|---|---|---|---|
| | | | | |

*Alex's own accesses will be removed on <date>: steps.*

## What it costs each month

| Item | Low | Expected | High | Measured or estimate |
|---|---|---|---|---|
| AI model usage | | | | |
| Hosting | | | | |

*A spending cap of … per month is set: beyond it the tool stops calling the AI model
and tells you. Where to change it.*

## Known limits

| Limit | What happens at ten times the volume | What would fix it |
|---|---|---|
| | | |

## Your data

*Which personal data is processed, where it is stored, how long it is kept, who can see
it, what is sent to the AI provider.*

*How old data is erased: the command `uv run python -m core purge --older-than <days> --confirm`
deletes the previews left by simulations and erases the content of finished actions
(done or rejected) older than that number of days; the fact that they ran is kept.
Without `--confirm` it only counts what it would erase. It never touches actions still
waiting for a decision: someone must reject or handle them first, then run it again.
Old files in the `logs/` folder are deleted by hand. Write who runs the command, how
often (a monthly schedule line exists in `docs/recipes/scheduling.md`) and after how
many days, as agreed in the personal data check.*

## If something goes wrong

*See the runbook (`04-runbook.md`). Who to call, and until when Alex is available.*

## Handoff checklist

- [ ] I have seen each automation run in simulation.
- [ ] I know how to stop everything.
- [ ] I know how to approve and reject.
- [ ] The keys are in my name and I know where they are.
- [ ] Alex's accesses have a removal date.

*Date and signatures.*
