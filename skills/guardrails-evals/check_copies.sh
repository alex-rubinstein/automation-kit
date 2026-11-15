#!/bin/bash
# Find stale copies of the guardrail test templates.
#
# The guardrails-evals skill copies three test files into each automation
# (conftest.py, test_guardrails_gate.py, test_guardrails_faults.py). When the skill or
# core/ changes, old copies no longer test what they should. This script compares every
# copy in a project with the templates next to it.
#
# Usage: check_copies.sh <project folder>      (exit code 1 if a copy is stale)
#
# The only line a copy may change is the one starting with NO_APPROVAL_NEEDED
# (keep it on one line). Settings an automation needs go in fixtures/test_settings.json.
set -uo pipefail

TEMPLATES="$(cd "$(dirname "$0")" && pwd)/templates/tests"
PROJECT="${1:-.}"
stale=0
checked=0

for tests in "$PROJECT"/automations/*/tests; do
  [ -d "$tests" ] || continue
  for name in conftest.py test_guardrails_gate.py test_guardrails_faults.py; do
    [ -f "$tests/$name" ] || continue
    checked=$((checked + 1))
    if ! diff -q <(grep -v '^NO_APPROVAL_NEEDED' "$TEMPLATES/$name") \
                 <(grep -v '^NO_APPROVAL_NEEDED' "$tests/$name") > /dev/null; then
      echo "STALE  $tests/$name"
      stale=$((stale + 1))
    fi
  done
done

if [ "$stale" -gt 0 ]; then
  echo
  echo "$stale stale file(s). For each one: copy it again from"
  echo "  $TEMPLATES"
  echo "then put the NO_APPROVAL_NEEDED line back in test_guardrails_gate.py and run the tests."
  exit 1
fi
echo "$checked copied guardrail test file(s) checked: all up to date."
