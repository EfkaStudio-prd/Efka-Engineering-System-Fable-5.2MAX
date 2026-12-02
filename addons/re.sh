#!/usr/bin/env bash
# Add-on re: REA (rea-agents), the reverse-engineering evidence MCP. Pinned, pre-fetched, version checked.
# Use it per session: `ees re` (starts Claude Code with re/mcp.re.json). It is not loaded in normal sessions.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
ensure_node || exit 1
if dry; then log "  [dry-run] npx -y $REA_PKG --version"; exit 0; fi
log "  mengambil $REA_PKG (sekali, masuk cache npm)"
got="$(timeout 300 npx -y "$REA_PKG" --version < /dev/null 2>> "$EES_LOG" | tail -1)"
want="${REA_PKG##*@}"
[ "$got" = "$want" ] || { warn "REA melaporkan versi '$got', yang diharapkan '$want'"; exit 1; }
log "  REA $got siap. Pakai dari root proyek: ees re"
ees_record addon "re=$got"
