#!/usr/bin/env bash
# Efka Engineering System Fable 5.2 MAX: one-command installer for Ubuntu, Debian and WSL2.
#
#   bash install.sh                 pasang profil std (tanya sekali sebelum mulai)
#   bash install.sh --yes           tanpa tanya
#   bash install.sh --profile max   semua add-on yang teruji
#   bash install.sh --with gh,kaitai
#   bash install.sh --harness codex,gemini   pasang CLI agent lain dan jadikan adapter bawaan proyek baru
#                                            (pilihan: claude, codex, gemini, opencode, copilot, cursor)
#   bash install.sh --dry-run       tampilkan rencana, tidak mengubah apa pun
#   bash install.sh --fix-sandbox   pasang profil AppArmor resmi untuk bubblewrap (Ubuntu 24.04+)
#   bash install.sh --uninstall     lepas dari mesin ini (proyekmu tidak disentuh)
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SRC/lib/common.sh"
MIN_CLAUDE="2.1.314"
VERSION="$(cat "$SRC/VERSION" 2>/dev/null || echo 0.0.0)"
PROFILE="std"; WITH=""; HARNESS=""; HARNESS_IDS=""; NO_APT=0; NO_CLAUDE=0; ACTION="install"
export EES_YES="${EES_YES:-0}" EES_DRY_RUN="${EES_DRY_RUN:-0}"
APT_CORE=(git curl ca-certificates python3 bubblewrap socat ripgrep jq unzip xz-utils)
FAILED=()

usage() { sed -n '2,13p' "$SRC/install.sh" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --yes|-y) EES_YES=1 ;;
    --dry-run) EES_DRY_RUN=1 ;;
    --profile) PROFILE="${2:-}"; shift ;;
    --profile=*) PROFILE="${1#*=}" ;;
    --with) WITH="${2:-}"; shift ;;
    --with=*) WITH="${1#*=}" ;;
    --harness) HARNESS="${2:-}"; shift ;;
    --harness=*) HARNESS="${1#*=}" ;;
    --no-apt) NO_APT=1 ;;
    --no-claude) NO_CLAUDE=1 ;;
    --fix-sandbox) ACTION="fix-sandbox" ;;
    --uninstall) ACTION="uninstall" ;;
    --help|-h) usage; exit 0 ;;
    *) echo "opsi tidak dikenal: $1"; usage; exit 2 ;;
  esac
  shift
done
case "$PROFILE" in
  min) ADDONS="" ;;
  std) ADDONS="node re" ;;
  max) ADDONS="node re browser dotnet kaitai android gh" ;;
  *) echo "profil tidak dikenal: $PROFILE (pilih min, std atau max)"; exit 2 ;;
esac
for a in ${WITH//,/ }; do case " $ADDONS " in *" $a "*) ;; *) ADDONS="$ADDONS $a" ;; esac; done
for h in ${HARNESS//,/ }; do
  case "$h" in
    claude) ;;
    codex|gemini|opencode|copilot) case " $ADDONS " in *" $h "*) ;; *) ADDONS="$ADDONS $h" ;; esac; HARNESS_IDS="$HARNESS_IDS,$h" ;;
    cursor) HARNESS_IDS="$HARNESS_IDS,$h" ;;
    *) echo "harness tidak dikenal: $h (pilih claude, codex, gemini, opencode, copilot, cursor)"; exit 2 ;;
  esac
done
HARNESS_IDS="${HARNESS_IDS#,}"
if [ -n "$HARNESS" ]; then case ",$HARNESS," in *,claude,*) ;; *) NO_CLAUDE=1 ;; esac; fi
for a in $ADDONS; do [ -f "$SRC/addons/$a.sh" ] || { echo "add-on tidak dikenal: $a"; exit 2; }; done

sandbox_ok() { bwrap --ro-bind / / --dev /dev --proc /proc --unshare-net true >/dev/null 2>&1; }

fix_apparmor() { # official fix from the Claude Code sandboxing docs for Ubuntu's user-namespace restriction
  local S
  S="$(sudo_cmd)" || { warn "butuh sudo untuk memasang profil AppArmor"; return 1; }
  if dry; then log "  [dry-run] tulis /etc/apparmor.d/bwrap lalu muat ulang AppArmor"; return 0; fi
  $S tee /etc/apparmor.d/bwrap > /dev/null <<'PROFILE'
abi <abi/4.0>,
include <tunables/global>

profile bwrap /usr/bin/bwrap flags=(unconfined) {
  userns,
  include if exists <local/bwrap>
}
PROFILE
  $S apparmor_parser -r /etc/apparmor.d/bwrap >> "$EES_LOG" 2>&1 || $S systemctl reload apparmor >> "$EES_LOG" 2>&1
}

preflight() {
  case "$(uname -s)" in
    Linux) ;;
    Darwin) die "macOS belum didukung di rilis ini (kit belum diuji di sana)." ;;
    *) die "Jalankan di dalam WSL2 (Ubuntu), bukan di Git Bash atau PowerShell. Lihat docs/WINDOWS-WSL2.md" ;;
  esac
  local rel; rel="$(cat /proc/sys/kernel/osrelease 2>/dev/null || true)"
  case "$rel" in
    *[Mm]icrosoft*) case "$rel" in *WSL2*|*microsoft-standard*) ;; *) die "Ini WSL1. Sandbox butuh WSL2: wsl --set-version <distro> 2" ;; esac ;;
  esac
  if [ "$(id -u)" = "0" ] && [ "${EES_ALLOW_ROOT:-0}" != "1" ]; then
    die "Jangan jalankan sebagai root atau dengan sudo. Pakai user biasa; skrip minta sudo sendiri saat perlu."
  fi
}

plan() {
  log "Efka Engineering System Fable 5.2 MAX $VERSION"
  log "Sumber kit : $SRC"
  log "Profil     : $PROFILE   add-on: ${ADDONS:-tidak ada}"
  [ -z "$HARNESS" ] || log "Harness    : $HARNESS   (adapter bawaan proyek baru: ${HARNESS_IDS:-tidak ada}; Cursor dipasang sendiri)"
  log "Yang akan dilakukan:"
  [ "$NO_APT" = 1 ] || log "  1. paket apt yang belum ada (pakai sudo): ${APT_CORE[*]}"
  [ "$NO_CLAUDE" = 1 ] || log "  2. Claude Code dari installer resmi claude.ai (channel stable), kalau belum ada atau terlalu lama"
  log "  3. cek sandbox bubblewrap; di Ubuntu 24.04+ pasang profil AppArmor resmi kalau perlu (sudo)"
  [ -z "$ADDONS" ] || log "  4. add-on: $ADDONS"
  log "  5. perintah \`ees\` di ~/.local/bin, blok PATH di ~/.bashrc, catatan di $EES_HOME"
  log "Tidak disentuh: ~/.claude/settings.json, kredensial, proyek yang sudah ada."
}

step_apt() {
  step "Paket sistem"
  if [ "$NO_APT" = 1 ]; then log "  dilewati (--no-apt)"; return 0; fi
  apt_install "${APT_CORE[@]}" || { warn "sebagian paket sistem belum terpasang"; FAILED+=("apt"); }
}

step_claude() {
  step "Claude Code"
  export PATH="$HOME/.local/bin:$PATH"
  local v=""
  if have claude; then
    v="$(claude --version 2>/dev/null | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
    if ver_ge "$v" "$MIN_CLAUDE"; then log "  Claude Code $v sudah ada, tidak disentuh"; ees_record claude "$v"; return 0; fi
    log "  Claude Code ${v:-?} lebih lama dari minimum $MIN_CLAUDE"
  fi
  if [ "$NO_CLAUDE" = 1 ]; then warn "pemasangan Claude Code dilewati (--no-claude)"; return 0; fi
  if dry; then log "  [dry-run] unduh https://claude.ai/install.sh ke file, lalu: bash <file> stable"; return 0; fi
  have curl || die "curl tidak ada. Pasang dulu: sudo apt-get install -y curl ca-certificates"
  local t; t="$(mktemp -d)"
  fetch "https://claude.ai/install.sh" "$t/claude-install.sh" || die "gagal mengunduh installer Claude Code (cek koneksi internet)"
  head -1 "$t/claude-install.sh" | grep -q '^#!' || die "installer Claude Code tidak terlihat seperti skrip shell, dibatalkan"
  log "  installer resmi diunduh ke file (sha256 $(sha256_of "$t/claude-install.sh")), tidak di-pipe ke shell"
  bash "$t/claude-install.sh" stable >> "$EES_LOG" 2>&1 || die "installer Claude Code gagal. Lihat $EES_LOG"
  rm -rf "$t"; hash -r 2>/dev/null || true
  have claude || die "claude belum ada di PATH setelah instalasi"
  v="$(claude --version 2>/dev/null | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
  ver_ge "$v" "$MIN_CLAUDE" || die "Claude Code $v masih di bawah minimum $MIN_CLAUDE"
  log "  Claude Code $v terpasang"; ees_record claude "$v"
}

step_sandbox() {
  step "Sandbox (bubblewrap)"
  if ! have bwrap; then warn "bubblewrap belum terpasang, sandbox belum bisa dipakai"; FAILED+=("sandbox"); return 0; fi
  if dry; then log "  [dry-run] uji bwrap; pasang profil AppArmor kalau Ubuntu membatasi user namespace"; return 0; fi
  if sandbox_ok; then log "  sandbox bisa jalan"; return 0; fi
  if [ "$(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null)" = "1" ] && [ "$(command -v bwrap)" = "/usr/bin/bwrap" ]; then
    log "  Ubuntu membatasi user namespace lewat AppArmor. Memasang profil resmi untuk /usr/bin/bwrap (sudo)."
    if fix_apparmor && sandbox_ok; then log "  sandbox bisa jalan setelah profil AppArmor dipasang"; return 0; fi
  fi
  warn "sandbox belum bisa jalan. Proyek EES menolak start tanpa sandbox. Lihat docs/TROUBLESHOOTING.md"
  FAILED+=("sandbox")
}

step_addons() {
  local a
  for a in $ADDONS; do
    step "Add-on: $a"
    if EES_ROOT="$SRC" EES_HOME="$EES_HOME" EES_LOG="$EES_LOG" bash "$SRC/addons/$a.sh"; then :; else warn "add-on $a gagal"; FAILED+=("addon:$a"); fi
  done
}

step_link() {
  step "Perintah ees"
  if dry; then log "  [dry-run] ln -s $SRC/bin/ees ~/.local/bin/ees"; return 0; fi
  mkdir -p "$HOME/.local/bin" "$EES_HOME"
  chmod +x "$SRC/bin/ees" "$SRC/install.sh" "$SRC"/kit/.claude/hooks/*.sh "$SRC"/kit/.claude/hooks/*.py 2>/dev/null || true
  ln -sfn "$SRC/bin/ees" "$HOME/.local/bin/ees"
  log "  ~/.local/bin/ees -> $SRC/bin/ees"
}

BLOCK_START="# >>> EES Fable MAX >>>"
BLOCK_END="# <<< EES Fable MAX <<<"

step_path() {
  step "PATH"
  local rc
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ ! -f "$rc" ] && [ "$rc" != "$HOME/.bashrc" ]; then continue; fi
    if grep -qF "$BLOCK_START" "$rc" 2>/dev/null; then log "  $rc sudah punya blok PATH"; continue; fi
    if dry; then log "  [dry-run] tambah blok PATH ke $rc"; continue; fi
    printf '\n%s\nexport PATH="%s:$HOME/.local/bin:$PATH"\n%s\n' "$BLOCK_START" "$EES_BIN" "$BLOCK_END" >> "$rc"
    log "  blok PATH ditambahkan ke $rc (berlaku di terminal baru)"
  done
}

do_uninstall() {
  log "Melepas EES Fable MAX dari mesin ini"
  local rc
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$rc" ] && grep -qF "$BLOCK_START" "$rc"; then
      dry || sed -i "/^$BLOCK_START\$/,/^$BLOCK_END\$/d" "$rc"
      log "  blok PATH dihapus dari $rc"
    fi
  done
  if [ -L "$HOME/.local/bin/ees" ]; then dry || rm -f "$HOME/.local/bin/ees"; log "  ~/.local/bin/ees dihapus"; fi
  if [ -d "$EES_HOME" ]; then dry || rm -rf "$EES_HOME/runtime" "$EES_HOME/bin" "$EES_HOME/install.json"; log "  $EES_HOME/runtime, bin dan install.json dihapus"; fi
  log "Tidak dihapus: Claude Code, paket apt, folder kit ($SRC), dan proyekmu."
  log "Untuk melepas kit dari satu proyek: ees uninstall --yes (jalankan sebelum langkah ini)."
}

main() {
  if [ "$ACTION" = "uninstall" ]; then do_uninstall; exit 0; fi
  preflight
  if [ "$ACTION" = "fix-sandbox" ]; then
    fix_apparmor || die "profil AppArmor gagal dipasang"
    if sandbox_ok; then log "Sandbox bisa jalan."; exit 0; fi
    die "sandbox masih belum bisa jalan. Lihat docs/TROUBLESHOOTING.md"
  fi
  plan
  if dry; then log ""; log "(dry-run: tidak ada yang diubah)"; fi
  dry || confirm "Lanjutkan?" || { log "Dibatalkan."; exit 1; }
  if ! dry; then
    mkdir -p "$EES_HOME/logs"
    EES_LOG="$EES_HOME/logs/install-$(date +%Y%m%d-%H%M%S)-$$.log"; export EES_LOG
    : > "$EES_LOG"
  fi
  step_apt
  have python3 || die "python3 tidak ada. Pasang dulu: sudo apt-get install -y python3"
  step_claude
  step_sandbox
  export PATH="$EES_BIN:$HOME/.local/bin:$PATH"
  step_addons
  step_link
  step_path
  ees_record version "$VERSION"; ees_record src "$SRC"; ees_record profile "$PROFILE"
  [ -z "$HARNESS" ] || ees_record harness "$HARNESS_IDS"
  if dry; then log ""; log "Selesai (dry-run)."; exit 0; fi
  step "Pemeriksaan akhir (ees doctor)"
  local rc=0
  ( cd "$HOME" && python3 "$SRC/bin/ees" doctor ) || rc=$?
  log ""
  if [ "${#FAILED[@]}" -gt 0 ]; then log "Belum beres: ${FAILED[*]}"; fi
  if [ "$rc" = 0 ] && [ "${#FAILED[@]}" = 0 ]; then
    log "Selesai. Buka terminal baru, lalu:"
    log "  ees new proyek-pertama && cd proyek-pertama && claude"
    log "  di dalam Claude Code ketik: /ees-start"
    log "  Agent lain (codex, gemini, opencode, copilot, Cursor): ees harness add <nama> di dalam proyek, lalu minta \"pakai skill ees-start\""
    log "  Enam tim dan alatnya: ees team"
    exit 0
  fi
  log "Terpasang, tapi masih ada yang harus dibereskan (lihat baris FAIL di atas). Log: $EES_LOG"
  exit 3
}
main
