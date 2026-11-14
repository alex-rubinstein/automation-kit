"""Prove that the guards are really tested.

Run:  uv run python tests/prove_guards.py

What it does, for each line marked "# GUARD: <name>" in core/:
  1. copies the project to a temporary folder (your files are never changed)
  2. switches that guard off in the copy (its condition becomes "if False")
  3. runs the tests on the copy

A guard is PROVEN when the tests fail without it. If the tests still pass,
nothing would notice the guard being deleted: the script reports it and exits
with an error.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = re.compile(r"^(\s*)if .*:(\s*# GUARD: (\w+))\s*$", re.MULTILINE)


def run_tests(project: Path) -> tuple[bool, list[str]]:
    """Run pytest in `project`. Returns (all passed, names of failed tests)."""
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "tests", "-q", "--no-header", "-p", "no:cacheprovider"],
        cwd=project, capture_output=True, text=True, check=False,
    )
    failed = re.findall(r"^FAILED (\S+)", done.stdout, re.MULTILINE)
    return done.returncode == 0, failed


def copy_project(target: Path) -> None:
    for name in ("core", "tests", "integrations"):
        if (ROOT / name).exists():
            shutil.copytree(
                ROOT / name, target / name, ignore=shutil.ignore_patterns("__pycache__")
            )
    for name in ("pyproject.toml", ".gitignore"):
        shutil.copy(ROOT / name, target / name)


def main() -> int:
    names = sorted(
        {m.group(3) for f in (ROOT / "core").glob("*.py") for m in GUARD.finditer(f.read_text())}
    )
    with tempfile.TemporaryDirectory() as tmp:  # the untouched copy must pass first
        copy_project(Path(tmp))
        passed, _ = run_tests(Path(tmp))
    if not passed:
        print("The tests do not pass to begin with. Fix them first.")
        return 1

    unproven = []
    for name in names:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)
            copy_project(copy)
            for file in (copy / "core").glob("*.py"):
                source = file.read_text()
                disabled = GUARD.sub(
                    lambda m: f"{m.group(1)}if False:{m.group(2)}" if m.group(3) == name  # noqa: B023
                    else m.group(0),
                    source,
                )
                file.write_text(disabled)
            passed, failed = run_tests(copy)
        if passed or not failed:  # a real test must fail, not just a crash at start-up
            unproven.append(name)
            print(f"NOT PROVEN  {name}: the tests still pass without this guard")
        else:
            print(f"PROVEN      {name}: {len(failed)} test(s) fail without it")
            for test in failed:
                print(f"              {test}")

    print(f"\n{len(names) - len(unproven)}/{len(names)} guards proven.")
    return 1 if unproven else 0


if __name__ == "__main__":
    raise SystemExit(main())
