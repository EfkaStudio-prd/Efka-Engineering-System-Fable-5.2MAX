#!/usr/bin/env bash
set -u
T=$(mktemp -d)
echo "== download installer"; curl -fsSL https://claude.ai/install.sh -o "$T/install.sh"; echo "rc=$?"
sha256sum "$T/install.sh"; wc -c "$T/install.sh"; echo "--- head"; head -30 "$T/install.sh"
echo "== run installer (stable)"; ( time bash "$T/install.sh" stable ) 2>&1 | tail -25
export PATH="$HOME/.local/bin:$PATH"
echo "== which"; command -v claude; ls -la "$HOME/.local/bin/" 2>&1 | head; ls "$HOME/.local/share/claude/versions/" 2>&1
echo "== version"; claude --version 2>&1
echo "== help"; timeout 30 claude --help < /dev/null 2>&1 | head -170
for s in "plugin --help" "mcp --help" "auth --help" "plugin validate --help"; do
  echo "--- claude $s"; timeout 20 claude $s < /dev/null 2>&1 | head -45
done
echo "== doctor (empty dir)"; ( cd "$T" && timeout 60 claude doctor < /dev/null 2>&1 | head -80; echo "doctor rc=${PIPESTATUS[0]}" )
exit 0
