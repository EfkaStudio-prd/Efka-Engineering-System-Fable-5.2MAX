#!/usr/bin/env bash
set -u
echo "== npm view"
for p in "rea-agents@7.0.0" "rea-agents" "@playwright/mcp@0.0.86" "@playwright/mcp" "@anthropic-ai/claude-code" "@openai/codex"; do
  printf '%s => ' "$p"; npm view "$p" version 2>&1 | tail -1
done
echo "== rea engines/bin"; npm view rea-agents@7.0.0 engines bin --json 2>&1 | head -20
echo "== node dist"
curl -fsSL https://nodejs.org/dist/index.json | python3 -c '
import json, sys
d = json.load(sys.stdin); seen = {}
for r in d:
    m = r["version"].split(".")[0]
    if m not in seen:
        seen[m] = (r["version"], r.get("lts"), r.get("date"))
for m in ("v26", "v24", "v22", "v20"):
    print(m, seen.get(m))
' 2>&1
echo "== github latest releases"
for r in skylot/jadx kaitai-io/kaitai_struct_compiler NationalSecurityAgency/ghidra icsharpcode/ILSpy cli/cli; do
  printf '%s => ' "$r"
  curl -fsSL -H "Authorization: Bearer ${GH_TOKEN:-}" "https://api.github.com/repos/$r/releases/latest" 2>&1 | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin); print(d.get("tag_name"), d.get("published_at"), [a["name"] for a in d.get("assets", [])][:14])
except Exception as e:
    print("ERR", e)
' 2>&1 | tail -1
done
exit 0
