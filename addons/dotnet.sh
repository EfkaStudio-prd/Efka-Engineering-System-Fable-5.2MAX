#!/usr/bin/env bash
# Add-on dotnet: ilspycmd, to read .NET assemblies as C# (REA gives metadata and CIL; ILSpy gives readable code).
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 DOTNET_ROLL_FORWARD=Major PATH="$HOME/.dotnet/tools:$PATH"
if dry; then log "  [dry-run] pasang .NET SDK kalau belum ada, lalu dotnet tool ilspycmd yang cocok dengan SDK itu"; exit 0; fi
have dotnet || apt_install dotnet-sdk-8.0 || { warn ".NET SDK gagal dipasang"; exit 1; }
sdk="$(dotnet --version 2>/dev/null)"; major="${sdk%%.*}"
log "  dotnet $sdk"
# ilspycmd follows the .NET release it was built for: 9.x needs .NET 8, newer ones need .NET 10 or later.
if [ -n "${ILSPYCMD_VERSION:-}" ]; then cands=("$ILSPYCMD_VERSION")
elif [ "${major:-0}" -ge 10 ] 2>/dev/null; then cands=("")
else cands=("9.*" "9.1.0.7988" "8.2.0.7535" ""); fi
got=""
for c in "${cands[@]}"; do
  if dotnet tool update -g ilspycmd ${c:+--version "$c"} >> "$EES_LOG" 2>&1; then got="${c:-terbaru}"; break; fi
done
[ -n "$got" ] || { warn "dotnet tool ilspycmd gagal dipasang (dicoba: ${cands[*]:-terbaru})"; exit 1; }
v="$("$HOME/.dotnet/tools/ilspycmd" --version 2>> "$EES_LOG" | head -1)"
if [ -z "$v" ]; then
  warn "ilspycmd terpasang tapi tidak bisa jalan dengan runtime ini. Runtime yang ada:"
  dotnet --list-runtimes 2>&1 | sed 's/^/    /' | tee -a "$EES_LOG"
  exit 1
fi
mkdir -p "$EES_BIN" && rm -f "$EES_BIN/ilspycmd"
printf '#!/usr/bin/env bash\nexport DOTNET_ROLL_FORWARD=Major DOTNET_NOLOGO=1\nexec "%s/.dotnet/tools/ilspycmd" "$@"\n' "$HOME" > "$EES_BIN/ilspycmd"
chmod +x "$EES_BIN/ilspycmd"
log "  ilspycmd siap: $v"
ees_record addon "dotnet=$v"
