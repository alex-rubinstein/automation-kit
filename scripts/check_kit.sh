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

echo "5. No secret, and no .env file, anywhere in the kit"
pattern='sk-ant-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|BEGIN [A-Z ]*PRIVATE KEY'
if grep -rIlE "$pattern" . --exclude-dir=.git --exclude-dir=.venv --exclude=check_kit.sh \
    --exclude=test_no_secrets.py 2>/dev/null | grep -q .; then
  fail "a file looks like it contains a secret (run the grep of this script to find it)"
fi
if find . -name '.env' -not -path './.git/*' -not -path '*/.venv/*' | grep -q .; then
  fail "a .env file exists inside the kit"
fi

echo "6. Nothing in the kit depends on one model name"
if grep -rIil "fable" skills agents template --exclude-dir=.venv --exclude=uv.lock | grep -q .; then
  fail "a skill, agent or template file mentions a specific model family by name"
fi

echo "7. Copies of the guardrail test templates are up to date"
bash skills/guardrails-evals/check_copies.sh template > /tmp/check_kit_copies.$$ 2>&1 \
  || { cat /tmp/check_kit_copies.$$; fail "stale copies of guardrail test templates"; }
rm -f /tmp/check_kit_copies.$$

if [ "${1:-}" = "--full" ]; then
  echo "8. Template: tests, linter, guard proofs, guardrail templates"
  export PATH="$HOME/.local/bin:$PATH"
  ( cd template && uv run pytest -q >/dev/null 2>&1 ) || fail "template: pytest"
  ( cd template && uv run ruff check . >/dev/null 2>&1 ) || fail "template: ruff"
  ( cd template && uv run python tests/prove_guards.py >/dev/null 2>&1 ) || fail "template: prove_guards"
  ( cd template && uv run python ../scripts/check_guardrail_templates.py "$KIT" >/dev/null 2>&1 ) \
    || fail "guardrail test templates"
fi

echo
if [ "$problems" -eq 0 ]; then echo "All checks passed."; else echo "$problems problem(s)."; fi
[ "$problems" -eq 0 ]
