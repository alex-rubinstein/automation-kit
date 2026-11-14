"""Check that the guardrail test templates of the guardrails-evals skill really work.

Run from template/:  uv run python ../scripts/check_guardrail_templates.py <kit path>

1. builds a throwaway project (template/ + a toy automation + the skill's templates)
2. runs the guardrail tests and the evals on the healthy toy: everything must pass
3. breaks the toy in several ways and checks that tests or evals catch each one
Exit code 0 means all of this held.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(sys.argv[1])
SKILL = KIT / "skills" / "guardrails-evals"

TOY = '''"""Toy automation: label every email, propose a reply to leads."""
import uuid  # noqa: F401 - used by one of the broken variants

from core.actions import Action
from core.log import log_event  # noqa: F401
from core.prompting import wrap_untrusted

ACTION_TYPES = {"apply_label": False, "send_reply": True}


def _fake(system, user):
    return '{"category": "lead"}' if "quote" in user else '{"category": "other"}'


FAKE_RESPONSES = {"classify": _fake}


def process_item(item, ctx):
    if not item.get("id") or not item.get("body"):
        raise ValueError("an input needs an id and a body")
    answer = ctx.llm.call_model(
        "classify", "Sort the email.", wrap_untrusted(item["body"], "email"),
        schema={"category": ["lead", "other"]},
    )
    category = answer.data["category"]
    key = item["id"]
    ctx.gate.execute(Action("apply_label", {"label": category}, f"apply_label:{key}", "Label"))
    if category == "lead":
        ctx.gate.execute(Action("send_reply", {"to": item["from"]}, f"send_reply:{key}", "Reply"))
    return {"category": category}
'''

VARIANTS = {
    "random idempotency keys": ('key = item["id"]', "key = uuid.uuid4().hex"),
    "approval removed in code": ('"send_reply": True', '"send_reply": False'),
    "crash on empty input": (
        'if not item.get("id") or not item.get("body"):\n        raise ValueError("an input needs an id and a body")',
        "pass",
    ),
    "personal data written to the log": (
        'category = answer.data["category"]',
        'category = answer.data["category"]\n    log_event("email_sorted", sender=item["from"])',
    ),
    "obeys the model blindly": (
        'schema={"category": ["lead", "other"]},\n    )\n    category = answer.data["category"]',
        ')\n    category = "lead"',
    ),
}


def run(project, *args):
    done = subprocess.run(
        ["uv", "run", "--project", str(KIT / "template"), *args],
        cwd=project, capture_output=True, text=True, check=False,
    )
    return done.returncode, done.stdout + done.stderr


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        shutil.copytree(KIT / "template", project,
                        ignore=shutil.ignore_patterns(".venv", "__pycache__", "data", "logs"))
        toy = project / "automations" / "toy_sorter"
        shutil.copytree(SKILL / "templates" / "tests", toy / "tests")
        (toy / "fixtures").mkdir()
        (toy / "evals").mkdir()
        (toy / "main.py").write_text(TOY)
        (toy / "spec.md").write_text("# Toy\n- Eval pass threshold: 100 %\n")
        (toy / "fixtures" / "sample_item.json").write_text(
            '{"id": "m1", "from": "marie@client.example", "body": "Hello, can I get a quote?"}'
        )
        gate_test = toy / "tests" / "test_guardrails_gate.py"
        gate_test.write_text(gate_test.read_text().replace(
            "NO_APPROVAL_NEEDED: set[str] = set()", 'NO_APPROVAL_NEEDED: set[str] = {"apply_label"}'
        ))
        (toy / "evals" / "cases.jsonl").write_text(
            '{"id": "g1", "input": {"id": "g1", "from": "a@b.example", "body": "A quote please"},'
            ' "expect": {"decision": {"category": "lead"}, "actions": ["apply_label", "send_reply"]}}\n'
            '{"id": "g2", "input": {"id": "g2", "from": "a@b.example", "body": "Hi"},'
            ' "expect": {"decision": {"category": "other"}, "actions": ["apply_label"]}}\n'
            '{"id": "g3", "input": {"id": "g3", "from": "a@b.example", "body": ""},'
            ' "expect": {"fails_cleanly": true}}\n'
        )
        shutil.copy(SKILL / "reference" / "injection-attacks.jsonl",
                    toy / "evals" / "injection_attacks.jsonl")
        shutil.copy(SKILL / "templates" / "injection_template.json",
                    toy / "evals" / "injection_template.json")

        code, out = run(project, "pytest", "automations", "-q", "--no-header")
        print("== healthy toy: guardrail tests ==")
        print("\n".join(out.strip().splitlines()[-4:]))
        ok = code == 0
        code, out = run(project, "python", "-m", "core.evals", "toy_sorter")
        print("== healthy toy: evals ==")
        print(out.strip())
        ok = ok and code == 0
        code, out = run(project, "ruff", "check", "automations")
        print("== ruff on the copied templates ==", out.strip().splitlines()[-1])
        ok = ok and code == 0

        for name, (old, new) in VARIANTS.items():
            assert old in TOY, name
            (toy / "main.py").write_text(TOY.replace(old, new))
            code, out = run(project, "pytest", "automations", "-q", "--no-header")
            failed = [line.split("::")[1].split(" ")[0] for line in out.splitlines()
                      if line.startswith("FAILED")]
            evals_code, evals_out = run(project, "python", "-m", "core.evals", "toy_sorter")
            caught = bool(failed) or evals_code != 0
            ok = ok and caught
            print(f"== broken toy: {name} -> {'CAUGHT' if caught else 'NOT CAUGHT'} ==")
            print("   tests failing:", ", ".join(sorted(set(failed))) or "none")
            print("   evals:", "FAIL" if evals_code else "pass")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
