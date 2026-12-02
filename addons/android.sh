#!/usr/bin/env bash
# Add-on android: JADX (pinned release) + a full JDK, for static APK analysis. On 16 GB RAM limit JADX threads (-j 2).
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
if dry; then log "  [dry-run] pasang JDK, unduh $JADX_ZIP (tag $JADX_TAG) ke $EES_RUNTIME"; exit 0; fi
have javac || apt_install default-jdk-headless || { warn "JDK gagal dipasang"; exit 1; }
have unzip || apt_install unzip || exit 1
d="$EES_RUNTIME/jadx-${JADX_TAG#v}"
if [ ! -f "$d/bin/jadx" ]; then
  t="$(mktemp -d)"
  gh_release_asset skylot/jadx "$JADX_TAG" "$JADX_ZIP" "$t/$JADX_ZIP" "$JADX_SHA256" || exit 1
  mkdir -p "$d" && unzip -q -o "$t/$JADX_ZIP" -d "$d" || { warn "gagal mengekstrak $JADX_ZIP"; exit 1; }
  rm -rf "$t"
fi
chmod +x "$d/bin/jadx" "$d/bin/jadx-gui" 2>/dev/null
mkdir -p "$EES_BIN" && ln -sfn "$d/bin/jadx" "$EES_BIN/jadx"
v="$("$EES_BIN/jadx" --version 2>> "$EES_LOG" | tail -1)"
[ -n "$v" ] || { warn "jadx tidak bisa jalan"; exit 1; }
log "  jadx $v siap"
ees_record addon "android=$v"
