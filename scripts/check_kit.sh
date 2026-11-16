#!/bin/bash
# Static checks on the kit itself (test T1 of DESIGN.md section 8).
#
#   scripts/check_kit.sh          fast checks on files
#   scripts/check_kit.sh --full   also runs the template's tests, linter and guard proofs
#
# Exit code 0 means everything passed.
set -uo pipefail

KIT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$KIT"
problems=0
fail() { echo "FAIL  $1"; problems=$((problems + 1)); }

# Files and folders that are not part of the kit's own content.
skip='/\.git/|/\.venv/|__pycache__|/\.pytest_cache/|/\.ruff_cache/|/\.claude/|/\.github/'

echo "1. Skills have a valid header and stay short"
for file in skills/*/SKILL.md; do
  folder="$(basename "$(dirname "$file")")"
  [ "$(head -1 "$file")" = "---" ] || fail "$file: must start with ---"
  grep -q "^name: $folder\$" "$file" || fail "$file: 'name:' must equal the folder name"
  grep -q "^description: ." "$file" || fail "$file: missing description"
  for heading in Purpose "When to use" Inputs Steps Outputs Guardrails "Done when"; do
    grep -q "^## $heading" "$file" || fail "$file: missing section '## $heading'"
  done
done

echo "2. Agents have a valid header"
for file in agents/*.md; do
  [ "$(basename "$file")" = "README.md" ] && continue
  for field in name description tools model; do
    grep -q "^$field: ." "$file" || fail "$file: missing '$field:'"
  done
done

echo "3. No Markdown or Python file above 200 lines (DESIGN.md is the one exception)"
find . -type f \( -name '*.md' -o -name '*.py' \) | grep -Ev "$skip" | while IFS= read -r file; do
  [ "$file" = "./DESIGN.md" ] && continue
  lines="$(wc -l < "$file")"
  [ "$lines" -le 200 ] || echo "FAIL  $file: $lines lines"
done > /tmp/check_kit_long.$$
cat /tmp/check_kit_long.$$
problems=$((problems + $(wc -l < /tmp/check_kit_long.$$)))
rm -f /tmp/check_kit_long.$$

echo "4. Every folder has a README.md (a skill's SKILL.md covers its sub-folders)"
find . -type d | grep -Ev "$skip|^\./\.git\$|^\.\$" | grep -Ev '/\.[^/]+$' | while IFS= read -r dir; do
  case "$dir" in ./skills/*/*) continue ;; esac
  [ -f "$dir/README.md" ] || [ -f "$dir/SKILL.md" ] || echo "FAIL  $dir: no README.md"
done > /tmp/check_kit_readme.$$
cat /tmp/check_kit_readme.$$
problems=$((problems + $(wc -l < /tmp/check_kit_readme.$$)))
rm -f /tmp/check_kit_readme.$$

echo "5. No secret in what git tracks or would see, and no .env file git tracks or would see"
# Only files git tracks, or that are untracked and NOT ignored. Ignored files (such as the
# real template/.env of the person working on the kit) are neither listed nor read.
pattern='sk-ant-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|BEGIN [A-Z ]*PRIVATE KEY'
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  fail "the kit is not a git repository: check 5 needs git"
else
  if git ls-files --cached --others --exclude-standard | grep -E '(^|/)\.env$' | grep -q .; then
    fail "a file named .env is tracked by git or not ignored (add it to .gitignore)"
  fi
  if git grep --untracked -IlE "$pattern" -- . ':(exclude)scripts/check_kit.sh' \
      ':(exclude)template/tests/test_no_secrets.py' | grep -q .; then
    fail "a tracked or unignored file looks like it contains a secret (run: git grep --untracked -IlE '<pattern of check 5>')"
  fi
fi

echo "6. Nothing in the kit depends on one model name"
if grep -rIil "fable" skills agents template --exclude-dir=.venv --exclude=uv.lock | grep -q .; then
  fail "a skill, agent or template file mentions a specific model family by name"
fi

echo "7. Copies of the guardrail test templates are up to date"
bash skills/guardrails-evals/check_copies.sh template > /tmp/check_kit_copies.$$ 2>&1 \
  || { cat /tmp/check_kit_copies.$$; fail "stale copies of guardrail test templates"; }
rm -f /tmp/check_kit_copies.$$

echo "8. Guardrails reports carry exactly one valid Verdict line"
for file in skills/guardrails-evals/templates/guardrails-report.md template/docs/guardrails/*-report.md; do
  [ -f "$file" ] || continue
  [ "$(grep -cE '^Verdict:' "$file")" -eq 1 ] || fail "$file: needs exactly one line starting with 'Verdict:'"
  grep -qxE 'Verdict: (GO|NO-GO|PENDING LIVE EVAL)' "$file" \
    || fail "$file: the Verdict line must be exactly 'Verdict: GO', 'Verdict: NO-GO' or 'Verdict: PENDING LIVE EVAL'"
  # A GO is impossible while the personal data check still has a PENDING CLIENT answer.
  gdpr="${file%-report.md}-gdpr.md"
  if grep -qx 'Verdict: GO' "$file" && [ -f "$gdpr" ] \
      && grep 'PENDING CLIENT:' "$gdpr" | grep -qv '<question>'; then
    fail "$file: Verdict GO but $gdpr still has PENDING CLIENT answers"
  fi
done

if [ "${1:-}" = "--full" ]; then
  echo "9. Template: tests, linter, guard proofs, guardrail templates"
  export PATH="$HOME/.local/bin:$PATH"
  ( cd template && uv run pytest -q >/dev/null 2>&1 ) || fail "template: pytest"
  ( cd template && uv run ruff check . >/dev/null 2>&1 ) || fail "template: ruff"
  ( cd template && uv run python tests/prove_guards.py >/dev/null 2>&1 ) || fail "template: prove_guards"
  ( cd template && uv run python ../scripts/check_guardrail_templates.py "$KIT" >/dev/null 2>&1 ) \
    || fail "guardrail test templates"
  bash scripts/test_check_kit_env.sh >/dev/null 2>&1 || fail "scripts/test_check_kit_env.sh (test of check 5)"
fi

echo
if [ "$problems" -eq 0 ]; then echo "All checks passed."; else echo "$problems problem(s)."; fi
[ "$problems" -eq 0 ]
