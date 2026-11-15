"""Command line of the project:  uv run python -m core <command>

    run <name>                 dry run: read inputs, propose actions, execute nothing
    run <name> --live          real run. Also needs DRY_RUN=false in .env. Stops at approvals
    approvals list             what is waiting for a human, with the full content
    approvals approve <id> --by NAME [--note TEXT]
    approvals reject <id> --by NAME [--note TEXT]
    approvals retry <id> --by NAME      a failed or interrupted action, after checking
    execute [name]             execute approved actions (one automation, or all of them)
    eval <name>                run the evals and print the report
    costs                      model spending this month, per automation
    stop [reason] / resume     kill switch on / off
    purge --older-than DAYS [--confirm]   erase old personal data (see core/purge.py)

This file is thin glue. It never acts on the outside world itself: the handlers of
an automation are only handed to build_context(), and only the gate
(core/actions.py) may call them.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from dataclasses import replace

from core import approvals, killswitch, purge
from core.config import ConfigError, Settings, load_settings
from core.context import AUTOMATION_NAME, Context, build_context
from core.evals import run_evals
from core.log import setup_logging
from core.store import Store, now


def load_automation(name: str) -> object:
    """Import automations/<name>/main.py."""
    if not AUTOMATION_NAME.match(name):
        raise ConfigError(f"automation name must be snake_case, got {name!r}")
    try:
        return importlib.import_module(f"automations.{name}.main")
    except ModuleNotFoundError:
        raise ConfigError(f"no automation named {name!r} in automations/") from None


def automation_names(settings: Settings) -> list[str]:
    folder = settings.project_root / "automations"
    found = [p.parent.name for p in folder.glob("*/main.py")] if folder.exists() else []
    return sorted(name for name in found if not name.startswith("_"))


def open_context(name: str, settings: Settings) -> tuple[object, Context]:
    module = load_automation(name)
    fake = getattr(module, "FAKE_RESPONSES", None)  # canned answers: fake mode only
    ctx = build_context(
        name, settings, module.ACTION_TYPES, module.handlers(settings), fake_responses=fake
    )
    return module, ctx


def cmd_run(args: argparse.Namespace, settings: Settings) -> int:
    if not args.live:
        settings = replace(settings, dry_run=True)
    elif settings.dry_run:
        print("--live was given but DRY_RUN is not 'false' in .env: this stays a dry run.")
    if killswitch.is_on(settings):
        print("Kill switch is on (STOP file or KILL_SWITCH). Nothing was run.")
        return 1
    module, ctx = open_context(args.name, settings)
    setup_logging(settings, ctx.run_id)
    print(f"{'DRY RUN' if settings.dry_run else 'LIVE RUN'} of {args.name} ({ctx.run_id})")
    decisions = module.run(ctx) or []
    print(f"{len(decisions)} item(s) processed. What happened to each action:")
    for entry in ctx.store.list_audit():
        if entry["run_id"] == ctx.run_id:
            print(f"  [{entry['action_id']}] {entry['event']}: {entry['detail']}")
    print(approvals.digest(ctx.store))
    return 0


def cmd_approvals(args: argparse.Namespace, settings: Settings) -> int:
    store = Store(settings.db_path)
    if args.what == "list":
        print(approvals.digest(store))
        return 0
    decide = {
        "approve": approvals.approve, "reject": approvals.reject, "retry": approvals.retry_failed,
    }[args.what]
    try:
        action = decide(store, args.id, by=args.by, note=args.note)
    except approvals.ApprovalError as problem:
        print(f"Not done: {problem}")
        return 1
    print(f"Action {action['id']} ({action['type']}) is now '{action['status']}', by {args.by}.")
    return 0


def cmd_execute(args: argparse.Namespace, settings: Settings) -> int:
    names = [args.name] if args.name else automation_names(settings)
    for name in names:
        _, ctx = open_context(name, settings)
        setup_logging(settings, ctx.run_id)
        results = ctx.gate.execute_approved()  # the gate decides; nothing is called from here
        print(f"{name}: {len(results)} approved action(s)")
        for result in results:
            print(f"  [{result.action_id}] {result.outcome.value}: {result.detail}")
    return 0


def cmd_eval(args: argparse.Namespace, settings: Settings) -> int:
    report = run_evals(args.name, settings)
    print(report.summary())
    return 0 if report.passed else 1


def cmd_costs(args: argparse.Namespace, settings: Settings) -> int:
    month = now()[:7]
    rows = Store(settings.db_path).conn.execute(
        "SELECT automation, COUNT(*), SUM(cost_usd) FROM llm_calls WHERE ts LIKE ?"
        " GROUP BY automation ORDER BY automation", (f"{month}%",),
    ).fetchall()
    total = sum(row[2] for row in rows)
    print(f"Model spending in {month} (cap {settings.llm_budget_per_month_usd:.2f} USD):")
    for automation, calls, cost in rows:
        print(f"  {automation or '(no name)'}: {calls} call(s), {cost:.4f} USD")
    print(f"  TOTAL: {total:.4f} USD")
    return 0


def cmd_stop(args: argparse.Namespace, settings: Settings) -> int:
    path = killswitch.stop(settings, reason=args.reason)
    print(f"STOPPED. Nothing will act or call the model until 'resume' (file: {path}).")
    return 0


def cmd_resume(args: argparse.Namespace, settings: Settings) -> int:
    if killswitch.resume(settings):
        print("Resumed. Runs are allowed again.")
        return 0
    print("Still stopped: KILL_SWITCH is set in the environment (.env or the scheduler).")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m core", description="Project commands")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="run one automation (dry run unless --live)")
    run.add_argument("name")
    run.add_argument("--live", action="store_true", help="really act (needs DRY_RUN=false too)")
    run.set_defaults(handler=cmd_run)

    queue = commands.add_parser("approvals", help="the human approval queue")
    queue.add_argument("what", choices=["list", "approve", "reject", "retry"])
    queue.add_argument("id", nargs="?", type=int)
    queue.add_argument("--by", default="", help="name of the person who decides")
    queue.add_argument("--note", default="")
    queue.set_defaults(handler=cmd_approvals)

    execute = commands.add_parser("execute", help="execute approved actions")
    execute.add_argument("name", nargs="?")
    execute.set_defaults(handler=cmd_execute)

    evals = commands.add_parser("eval", help="run the evals of one automation")
    evals.add_argument("name")
    evals.set_defaults(handler=cmd_eval)

    commands.add_parser("costs", help="model spending this month").set_defaults(handler=cmd_costs)
    stop = commands.add_parser("stop", help="kill switch on")
    stop.add_argument("reason", nargs="?", default="stopped from the command line")
    stop.set_defaults(handler=cmd_stop)
    commands.add_parser("resume", help="kill switch off").set_defaults(handler=cmd_resume)
    cleanup = commands.add_parser("purge", help="erase old personal data (local database)")
    cleanup.add_argument("--older-than", type=int, required=True, metavar="DAYS")
    cleanup.add_argument("--confirm", action="store_true", help="erase (default: only count)")
    cleanup.set_defaults(handler=purge.command)
    return parser


def main(argv: list[str] | None = None, settings: Settings | None = None) -> int:
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    if args.command == "approvals" and args.what != "list" and args.id is None:
        print("Give the id of the action, for example: approvals approve 12 --by Alex")
        return 2
    try:
        return args.handler(args, settings or load_settings())
    except ConfigError as problem:
        print(f"Configuration problem: {problem}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
