#!/usr/bin/env bash
# Add-on dotnet: ilspycmd, to read .NET assemblies as C# (REA gives metadata and CIL; ILSpy gives readable code).
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 PATH="$HOME/.dotnet/tools:$PATH"
if dry; then log "  [dry-run] pasang .NET SDK kalau belum ada, lalu dotnet tool ilspycmd ${ILSPYCMD_VERSION:-terbaru}"; exit 0; fi
have dotnet || apt_install dotnet-sdk-8.0 || { warn ".NET SDK gagal dipasang"; exit 1; }
log "  dotnet $(dotnet --version 2>/dev/null)"
# shellcheck disable=SC2086
dotnet tool update -g ilspycmd ${ILSPYCMD_VERSION:+--version "$ILSPYCMD_VERSION"} >> "$EES_LOG" 2>&1 || { warn "dotnet tool ilspycmd gagal dipasang"; exit 1; }
v="$(ilspycmd --version 2>> "$EES_LOG" | head -1)"
if [ -z "$v" ]; then
  warn "ilspycmd terpasang tapi tidak bisa jalan dengan runtime ini. Runtime yang ada:"
  dotnet --list-runtimes 2>&1 | sed 's/^/    /' | tee -a "$EES_LOG"
  exit 1
fi
mkdir -p "$EES_BIN" && ln -sfn "$HOME/.dotnet/tools/ilspycmd" "$EES_BIN/ilspycmd"
log "  ilspycmd siap: $v"
ees_record addon "dotnet=$v"
