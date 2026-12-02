#!/usr/bin/env bash
# Add-on native: Ghidra (pinned release) + the JDK that release asks for, for native binaries and firmware.
# Large download (hundreds of MB). Static analysis only. Never flash a device from this machine.
set -u
ROOT="${EES_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
. "$ROOT/lib/common.sh"
. "$ROOT/addons/pins.env"
if dry; then log "  [dry-run] unduh $GHIDRA_ZIP (tag $GHIDRA_TAG) ke $EES_RUNTIME/ghidra, pasang JDK yang diminta rilis itu"; exit 0; fi
have unzip || apt_install unzip || exit 1
d="$EES_RUNTIME/ghidra"
if [ ! -f "$d/support/analyzeHeadless" ]; then
  t="$(mktemp -d)"
  gh_release_asset NationalSecurityAgency/ghidra "$GHIDRA_TAG" "$GHIDRA_ZIP" "$t/$GHIDRA_ZIP" "$GHIDRA_SHA256" || exit 1
  mkdir -p "$EES_RUNTIME" "$t/x" && unzip -q -o "$t/$GHIDRA_ZIP" -d "$t/x" || { warn "gagal mengekstrak $GHIDRA_ZIP"; exit 1; }
  top="$(find "$t/x" -mindepth 1 -maxdepth 1 -type d | head -1)"
  [ -f "$top/support/analyzeHeadless" ] || { warn "isi arsip Ghidra tidak seperti yang diharapkan"; exit 1; }
  rm -rf "$d" && mv "$top" "$d"
  rm -rf "$t"
fi
jmin="$(sed -n 's/^application\.java\.min=\([0-9]*\).*/\1/p' "$d/Ghidra/application.properties" 2>/dev/null | head -1)"
jmin="${jmin:-21}"
jdk_home() { local h; for h in /usr/lib/jvm/java-"$1"-openjdk-*; do [ -x "$h/bin/javac" ] && { echo "$h"; return 0; }; done; return 1; }
jh="$(jdk_home "$jmin")" || { apt_install "openjdk-$jmin-jdk-headless" && jh="$(jdk_home "$jmin")"; } \
  || { warn "Ghidra $GHIDRA_TAG minta JDK $jmin, dan paket openjdk-$jmin-jdk-headless tidak bisa dipasang lewat apt"; exit 1; }
log "  Ghidra minta JDK $jmin, memakai $jh"
lp="$d/support/launch.properties"
[ -f "$lp" ] && sed -i '/^JAVA_HOME_OVERRIDE=/d' "$lp"
printf 'JAVA_HOME_OVERRIDE=%s\n' "$jh" >> "$lp"
chmod +x "$d/support/analyzeHeadless" "$d/support/launch.sh" "$d/ghidraRun" 2>/dev/null
mkdir -p "$EES_BIN" && rm -f "$EES_BIN/ghidra-headless"
printf '#!/usr/bin/env bash\nexec "%s/support/analyzeHeadless" "$@"\n' "$d" > "$EES_BIN/ghidra-headless"
chmod +x "$EES_BIN/ghidra-headless"
t="$(mktemp -d)"
if timeout 600 "$EES_BIN/ghidra-headless" "$t" smoke -import /bin/true -noanalysis >> "$EES_LOG" 2>&1; then
  log "  Ghidra siap: ghidra-headless <folder proyek> <nama> -import <file>"
else
  warn "Ghidra terpasang tapi uji headless gagal (lihat log)"; rm -rf "$t"; exit 1
fi
rm -rf "$t"
ees_record addon "native=${GHIDRA_TAG}"
