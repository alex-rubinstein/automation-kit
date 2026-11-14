#!/bin/bash
# Make the kit's skills and agents available in every Claude Code project.
#
#   ./install.sh              link them into ~/.claude (edits in the kit apply at once)
#   ./install.sh --copy       copy instead of linking (if links cause trouble)
#   ./install.sh --uninstall  remove what this script installed, and nothing else
#
# It never replaces a skill or agent that it did not install itself.
set -euo pipefail

KIT="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
MODE="${1:-link}"
MARK=".installed-by-automation-kit"

ours() {  # is this path something we installed earlier?
  if [ -L "$1" ]; then
    case "$(readlink "$1")" in "$KIT"/*) return 0 ;; esac
  fi
  [ -f "$1/$MARK" ] && return 0
  [ -f "$1" ] && grep -q "$1" "$CLAUDE_DIR/automation-kit.copied" 2>/dev/null && return 0
  return 1
}

install_one() {  # install_one <source> <destination>
  if [ -e "$2" ] || [ -L "$2" ]; then
    if ours "$2"; then
      rm -rf "$2"
    else
      echo "skipped  $2 (exists and was not installed by this kit)"
      return 0
    fi
  fi
  if [ "$MODE" = "--copy" ]; then
    cp -R "$1" "$2"
    if [ -d "$2" ]; then touch "$2/$MARK"; else echo "$2" >> "$CLAUDE_DIR/automation-kit.copied"; fi
    echo "copied   $2"
  else
    ln -s "$1" "$2"
    echo "linked   $2"
  fi
}

remove_one() {
  if { [ -e "$1" ] || [ -L "$1" ]; } && ours "$1"; then
    rm -rf "$1"
    echo "removed  $1"
  fi
}

case "$MODE" in link|--copy|--uninstall) ;; *) echo "Unknown option: $MODE" >&2; exit 2 ;; esac
mkdir -p "$CLAUDE_DIR/skills" "$CLAUDE_DIR/agents"

for skill in "$KIT"/skills/*/; do
  name="$(basename "$skill")"
  [ -f "$skill/SKILL.md" ] || continue
  if [ "$MODE" = "--uninstall" ]; then remove_one "$CLAUDE_DIR/skills/$name"
  else install_one "$KIT/skills/$name" "$CLAUDE_DIR/skills/$name"; fi
done

for agent in "$KIT"/agents/*.md; do
  name="$(basename "$agent")"
  [ "$name" = "README.md" ] && continue
  if [ "$MODE" = "--uninstall" ]; then remove_one "$CLAUDE_DIR/agents/$name"
  else install_one "$agent" "$CLAUDE_DIR/agents/$name"; fi
done

if [ "$MODE" = "--uninstall" ]; then
  rm -f "$CLAUDE_DIR/automation-kit.path" "$CLAUDE_DIR/automation-kit.copied"
  echo "Uninstalled. The kit folder itself was not touched."
else
  echo "$KIT" > "$CLAUDE_DIR/automation-kit.path"
  echo "Done. Kit path saved in $CLAUDE_DIR/automation-kit.path"
  echo "Restart Claude Code, then type / to see the skills."
fi
