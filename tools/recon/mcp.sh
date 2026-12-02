#!/usr/bin/env bash
set -u
SRC="$(cd "$(dirname "$0")" && pwd)"
MAJOR=24
BASE="https://nodejs.org/dist/latest-v${MAJOR}.x"
T=$(mktemp -d)
echo "== node tarball (user-space, checksum verified)"
curl -fsSL "$BASE/SHASUMS256.txt" -o "$T/SHASUMS256.txt"; echo "shasums rc=$?"
F=$(grep -E 'node-v[0-9.]+-linux-x64\.tar\.xz$' "$T/SHASUMS256.txt" | awk '{print $2}' | head -1); echo "file=$F"
curl -fsSL "$BASE/$F" -o "$T/$F"; echo "dl rc=$?"
( cd "$T" && grep " $F\$" SHASUMS256.txt | sha256sum -c - ) 2>&1
mkdir -p "$HOME/.ees/runtime" && tar -xJf "$T/$F" -C "$HOME/.ees/runtime" && echo "extract ok"
export PATH="$HOME/.ees/runtime/${F%.tar.xz}/bin:$PATH"
node --version; npm --version
echo "== rea version"; ( time timeout 240 npx -y rea-agents@7.0.0 --version < /dev/null ) 2>&1 | tail -8
echo "== rea help"; timeout 90 npx -y rea-agents@7.0.0 --help < /dev/null 2>&1 | head -45
echo "== rea mcp probe"; PROBE_TIMEOUT=120 python3 "$SRC/mcp_probe.py" npx -y rea-agents@7.0.0 mcp 2>&1 | head -c 5000
echo; echo "== playwright mcp probe (pin 0.0.86)"; PROBE_TIMEOUT=120 python3 "$SRC/mcp_probe.py" npx -y @playwright/mcp@0.0.86 2>&1 | head -c 4000
echo; echo "== playwright mcp probe (latest)"; PROBE_TIMEOUT=120 python3 "$SRC/mcp_probe.py" npx -y @playwright/mcp@latest 2>&1 | head -c 2500
exit 0
