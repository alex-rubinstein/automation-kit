# Recipe: run an automation on a schedule

Only after the guardrails report says GO.

## Which scheduler?

The project remembers things in `data/state.db`: the approval queue, what was already
done (so nothing is sent twice), the cost ledger. The scheduler must keep that file.

| Situation | Use |
|---|---|
| The automation proposes actions that wait for approval, or must not repeat itself (almost always) | **cron on a machine that stays on** |
| The automation only reads and writes a report, with no memory needed | GitHub Actions is possible |

A machine that stays on: the client's office computer, or a small rented server
(about 5 EUR per month). The folder must not be inside iCloud or Dropbox.

## Option A — cron (default)

1. Put the project on the machine, run `uv sync`, create `.env` by hand.
2. Check a dry run by hand: `uv run python -m core run <name>`.
3. Open the schedule with `crontab -e` and add **one line per project**:

```
# every weekday at 08:00: propose actions, then carry out what was approved earlier
0 8 * * 1-5 cd /full/path/to/project && /full/path/to/uv run python -m core run <name> --live >> logs/cron.log 2>&1
30 8 * * 1-5 cd /full/path/to/project && /full/path/to/uv run python -m core execute >> logs/cron.log 2>&1
```

Find the full path of uv with `which uv`.

To respect the retention period agreed with the client, add a monthly line (here 90 days):

```
0 6 1 * * cd /full/path/to/project && /full/path/to/uv run python -m core purge --older-than 90 --confirm >> logs/cron.log 2>&1
```

Rules:

- **One run at a time.** Leave enough time between two lines so they never overlap.
  Two runs at once are safe (no action runs twice, no cap is passed), but they wait for
  each other on the database and their logs get mixed.
- `--live` does nothing while `.env` says `DRY_RUN=true`. Keep it that way for the
  first week and read `logs/` every day; then switch.
- Approvals are given by a person: `uv run python -m core approvals list`, then
  `approve <id> --by <name>`. An approval older than 72 hours must be given again.

## Option B — GitHub Actions

Rename `.github/workflows/schedule.yml.example` to `schedule.yml` and read the warning
at its top. Secrets go in the repository settings, never in the file. Scheduled
workflows can start late by several minutes and are paused by GitHub after 60 days
without activity in the repository.

## Stop a scheduled automation

`uv run python -m core stop` (or create a file named `STOP` in the project folder):
runs still start, but do nothing. To remove the schedule itself, delete the cron line.

## Check that it works

- `logs/run-YYYYMMDD.jsonl` has lines for today.
- `uv run python -m core costs` shows spending in line with the estimate.
- `uv run python -m core approvals list` is looked at by a named person every day.
