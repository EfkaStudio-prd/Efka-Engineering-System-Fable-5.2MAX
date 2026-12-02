#!/usr/bin/env bash
# Add-on kaitai: Kaitai Struct compiler, to describe binary formats as .ksy and generate parsers.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
if dry; then log "  [dry-run] unduh $KSC_DEB (tag $KSC_TAG) lalu apt install"; exit 0; fi
if ! have kaitai-struct-compiler; then
  S="$(sudo_cmd)" || { warn "butuh sudo untuk memasang paket .deb"; exit 1; }
  t="$(mktemp -d)"; chmod 755 "$t"
  gh_release_asset kaitai-io/kaitai_struct_compiler "$KSC_TAG" "$KSC_DEB" "$t/$KSC_DEB" "$KSC_SHA256" || exit 1
  $S apt-get update -qq >> "$EES_LOG" 2>&1 || true
  $S env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$t/$KSC_DEB" >> "$EES_LOG" 2>&1 || { warn "apt gagal memasang $KSC_DEB"; exit 1; }
  rm -rf "$t"
fi
v="$(kaitai-struct-compiler --version 2>> "$EES_LOG" | head -1)"
[ -n "$v" ] || { warn "kaitai-struct-compiler tidak bisa jalan (butuh Java runtime)"; exit 1; }
log "  $v"
ees_record addon "kaitai=$KSC_TAG"
