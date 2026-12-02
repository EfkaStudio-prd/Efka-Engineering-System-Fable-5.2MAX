#!/usr/bin/env bash
set -u
echo "== date"; date -u +%FT%TZ
echo "== os"; head -6 /etc/os-release; uname -a
echo "== cpu/mem"; nproc; free -m | head -2
echo "== runner"; echo "ImageOS=${ImageOS:-} ImageVersion=${ImageVersion:-} RUNNER_OS=${RUNNER_OS:-} HOME=$HOME SHELL=${SHELL:-}"
echo "== tools"
for c in bash git curl jq rg python3 node npm npx bwrap socat shellcheck gh java dotnet unzip xz gpg; do
  printf '%-10s ' "$c"
  if command -v "$c" >/dev/null 2>&1; then ( "$c" --version 2>&1 || "$c" -V 2>&1 || true ) | head -1; else echo MISSING; fi
done
echo "== userns"; sysctl kernel.apparmor_restrict_unprivileged_userns 2>&1; sysctl kernel.unprivileged_userns_clone 2>&1
echo "== bwrap test (before any change)"; ( bwrap --ro-bind / / --dev /dev --proc /proc --unshare-net true && echo BWRAP_OK ) 2>&1 | tail -2
exit 0
