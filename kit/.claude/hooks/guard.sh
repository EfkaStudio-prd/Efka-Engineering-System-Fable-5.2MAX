#!/usr/bin/env bash
# EES Fable MAX: fail-closed launcher for the guard hooks.
# Usage (from .claude/settings.json): bash "$CLAUDE_PROJECT_DIR"/.claude/hooks/guard.sh <bash|files|format|session>
# PreToolUse modes (bash, files) must BLOCK (exit 2) when the guard cannot run. Other modes never block.
mode="${1:-}"
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null && pwd)"
if command -v python3 >/dev/null 2>&1 && [ -f "$dir/ees_guard.py" ]; then
  exec python3 "$dir/ees_guard.py" "$mode"
fi
case "$mode" in
  bash|files)
    echo "EES guard cannot run (python3 or ees_guard.py is missing), so this call is blocked (fail closed). Ask the user to run: ees doctor" >&2
    exit 2 ;;
  *) exit 0 ;;
esac
