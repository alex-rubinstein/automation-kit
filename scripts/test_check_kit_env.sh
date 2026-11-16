#!/bin/bash
# Quick test of check 5 of check_kit.sh, in a throwaway folder (removed at the end):
#   - a fake .env that git ignores does NOT make check 5 fail;
#   - a fake .env that git does not ignore makes it fail;
#   - a fake key in a file git would see makes it fail, the same key in an ignored file does not.
# Only fake values are used. Run: bash scripts/test_check_kit_env.sh
set -uo pipefail

KIT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
failures=0
FAKE_KEY="sk-ant-$(printf 'a%.0s' $(seq 1 30))"

# Runs check_kit.sh in a fresh one-folder kit and prints only the lines of its check 5.
check5() {
  local dir="$1"
  ( cd "$dir" && bash scripts/check_kit.sh 2>&1 ) | sed -n '/^5\. /,/^6\. /p'
}

new_kit() {
  rm -rf "$TMP/kit" && mkdir -p "$TMP/kit/scripts" "$TMP/kit/template"
  cp "$KIT/scripts/check_kit.sh" "$TMP/kit/scripts/"
  git -C "$TMP/kit" init -q
}

expect() {  # expect <pass|fail> <label>
  local want="$1" label="$2" out
  out="$(check5 "$TMP/kit")"
  if echo "$out" | grep -q '^FAIL'; then got=fail; else got=pass; fi
  if [ "$got" = "$want" ]; then echo "ok    $label"; else echo "WRONG $label (wanted $want, got $got)"; failures=$((failures + 1)); fi
}

new_kit; printf '.env\n' > "$TMP/kit/template/.gitignore"
echo "FAKE=1" > "$TMP/kit/template/.env"
expect pass "ignored .env is not a failure"

new_kit; printf '.env\n' > "$TMP/kit/template/.gitignore"
echo "KEY=$FAKE_KEY" > "$TMP/kit/template/.env"
expect pass "a fake key inside an ignored .env is not read"

new_kit; echo "FAKE=1" > "$TMP/kit/template/.env"
expect fail ".env not ignored fails"

new_kit; printf '.env\n' > "$TMP/kit/.gitignore"; echo "FAKE=1" > "$TMP/kit/.env"
git -C "$TMP/kit" add -f .env
expect fail ".env tracked by git fails even if ignored"

new_kit; echo "token = $FAKE_KEY" > "$TMP/kit/template/notes.md"
expect fail "a fake key in a file git sees fails"

new_kit; printf 'notes.md\n' > "$TMP/kit/.gitignore"; echo "token = $FAKE_KEY" > "$TMP/kit/notes.md"
expect pass "a fake key in an ignored file is not read"

[ "$failures" -eq 0 ] && echo "All check-5 tests passed." || echo "$failures check-5 test(s) failed."
[ "$failures" -eq 0 ]
