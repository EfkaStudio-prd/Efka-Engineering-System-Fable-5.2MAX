#!/usr/bin/env bash
# CI job "unit": L0 lint + L1 guard hooks + L2 CLI and installer (offline). Usage: unit.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; mkdir -p "$EV"
{ . /etc/os-release 2>/dev/null; echo "$PRETTY_NAME"; uname -r; python3 --version; bash --version | head -1; git --version; } > "$EV/env.txt" 2>&1
git -C "$SRC" ls-tree -r HEAD | awk '{print $3, $4}' > "$EV/ls_tree.txt" 2>&1
python3 "$SRC/tools/lint_kit.py" --out "$EV/l0.json" > "$EV/l0.txt" 2>&1; echo "lint rc=$?" > "$EV/rc.txt"
python3 "$SRC/tests/run.py" --out "$EV/l12.json" > "$EV/l12.txt" 2>&1; echo "tests rc=$?" >> "$EV/rc.txt"
cat "$EV/rc.txt"; grep -h '^FAIL' -A1 "$EV/l0.txt" "$EV/l12.txt" | head -40
exit 0
