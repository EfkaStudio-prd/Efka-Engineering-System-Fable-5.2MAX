#!/usr/bin/env bash
# Add-on browser: Playwright MCP (pinned) + Chromium, so the agent can open and check your own web app.
# After this, run `ees add browser` inside a project to register the server in its .mcp.json.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
ensure_node || exit 1
if dry; then log "  [dry-run] ambil $PLAYWRIGHT_MCP_PKG, pasang Chromium dan pustaka sistemnya"; exit 0; fi
log "  mengambil $PLAYWRIGHT_MCP_PKG"
timeout 300 npx -y "$PLAYWRIGHT_MCP_PKG" --version < /dev/null >> "$EES_LOG" 2>&1 || { warn "$PLAYWRIGHT_MCP_PKG gagal dijalankan"; exit 1; }
pw="$(npm view "$PLAYWRIGHT_MCP_PKG" dependencies.playwright 2>> "$EES_LOG" | tr -d "'\" \n")"
[ -n "$pw" ] || { warn "versi playwright di dalam $PLAYWRIGHT_MCP_PKG tidak terbaca"; exit 1; }
log "  memasang Chromium untuk playwright $pw (ruang user, ~/.cache/ms-playwright)"
timeout 900 npx -y "playwright@$pw" install chromium >> "$EES_LOG" 2>&1 || { warn "unduhan Chromium gagal"; exit 1; }
log "  memasang pustaka sistem Chromium lewat apt (bisa minta password sudo)"
timeout 900 npx -y "playwright@$pw" install-deps chromium >> "$EES_LOG" 2>&1 \
  || { warn "pustaka sistem Chromium gagal dipasang. Jalankan sendiri: npx -y playwright@$pw install-deps chromium"; exit 1; }
log "  Playwright MCP siap ($PLAYWRIGHT_MCP_PKG, playwright $pw)"
ees_record addon "browser=${PLAYWRIGHT_MCP_PKG##*@}"
