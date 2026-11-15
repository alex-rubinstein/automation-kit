#!/bin/bash
# Copy the kit's template/ into a project folder, without ever overwriting a file.
#
# Usage: scaffold.sh <kit path> <target folder>
#
# The target may be empty, or be a mission folder (mission.toml, deliverables/, docs/).
# Anything else in it makes the script stop, so an existing project is never mixed up.
set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "Usage: scaffold.sh <kit path> <target folder>" >&2
  exit 2
fi

TEMPLATE="$1/template"
TARGET="$2"

if [ ! -f "$TEMPLATE/core/actions.py" ]; then
  echo "Not an automation-kit folder (no template/core/actions.py): $1" >&2
  exit 1
fi

mkdir -p "$TARGET"

# Refuse a folder that already holds something other than a mission folder.
for entry in "$TARGET"/* "$TARGET"/.[!.]*; do
  [ -e "$entry" ] || continue
  name="$(basename "$entry")"
  case "$name" in
    mission.toml|deliverables|docs|.git|.gitignore|.DS_Store) ;;
    *)
      echo "The target folder already contains '$name'." >&2
      echo "Use an empty folder, or a mission folder created by mission-kickoff." >&2
      exit 1
      ;;
  esac
done

case "$TARGET" in
  *"Mobile Documents"*|*iCloud*|*Dropbox*)
    echo "WARNING: this folder looks synced (iCloud or Dropbox). git and Python" >&2
    echo "environments work badly there. Prefer a folder such as ~/Projects/<client>." >&2
    ;;
esac

cd "$TEMPLATE"
find . -type f \
  ! -path './.venv/*' ! -path '*/__pycache__/*' \
  ! -path './.pytest_cache/*' ! -path './.ruff_cache/*' \
  ! -path './data/*.db' ! -path './logs/*.jsonl' \
  ! -path './docs/guardrails/classify_emails-*' ! -path './automations/*/evals/results/*' \
  ! -name '.env' ! -name 'STOP' ! -name '.DS_Store' -print |
while IFS= read -r file; do
  relative="${file#./}"
  destination="$TARGET/$relative"
  if [ -e "$destination" ]; then
    echo "kept     $relative"
  else
    mkdir -p "$(dirname "$destination")"
    cp "$file" "$destination"
    echo "created  $relative"
  fi
done

echo
echo "Template copied to: $TARGET"
echo "Next: cd there, run 'uv sync', then 'uv run pytest -q'."
