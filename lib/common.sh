#!/usr/bin/env bash
# Shared helpers for install.sh and addons/*.sh (EES Fable MAX). Source this file; do not execute it.
EES_HOME="${EES_HOME:-$HOME/.ees}"
EES_BIN="$EES_HOME/bin"
EES_RUNTIME="$EES_HOME/runtime"
EES_LOG="${EES_LOG:-/dev/null}"

log()  { printf '%s\n' "$*"; printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" >> "$EES_LOG" 2>/dev/null || true; }
step() { log ""; log "== $*"; }
warn() { log "PERINGATAN: $*"; }
die()  { log "GAGAL: $*"; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
dry()  { [ "${EES_DRY_RUN:-0}" = "1" ]; }

confirm() { # $1 = question. Honours EES_YES=1. Refuses to hang without a terminal.
  [ "${EES_YES:-0}" = "1" ] && return 0
  if [ ! -t 0 ]; then log "Butuh konfirmasi tapi tidak ada terminal. Ulangi dengan --yes."; return 1; fi
  local a; read -r -p "$1 [y/N] " a
  case "$a" in y|Y|ya|Ya|yes|Yes) return 0 ;; *) return 1 ;; esac
}

sudo_cmd() { # prints the prefix needed for root commands ("" when already root); fails when there is no way
  if [ "$(id -u)" = "0" ]; then echo ""; return 0; fi
  if have sudo; then echo "sudo"; return 0; fi
  return 1
}

apt_install() { # install the apt packages that are missing. $@ = package names
  local missing=() p S
  for p in "$@"; do dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p"); done
  if [ "${#missing[@]}" = 0 ]; then log "  paket apt sudah lengkap: $*"; return 0; fi
  if ! have apt-get; then warn "bukan sistem apt. Pasang manual: ${missing[*]}"; return 1; fi
  if ! S="$(sudo_cmd)"; then warn "tidak ada sudo. Pasang manual: apt-get install -y ${missing[*]}"; return 1; fi
  log "  memasang lewat apt: ${missing[*]}"
  if dry; then log "  [dry-run] $S apt-get install -y ${missing[*]}"; return 0; fi
  $S apt-get update -qq >> "$EES_LOG" 2>&1 || warn "apt-get update gagal, lanjut dengan indeks lama"
  $S env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "${missing[@]}" >> "$EES_LOG" 2>&1
}

fetch() { curl -fsSL --retry 3 --retry-delay 2 -o "$2" "$1"; }   # $1 url, $2 destination file
sha256_of() { sha256sum "$1" | awk '{print $1}'; }

ver_ge() { [ -n "${1:-}" ] && [ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }   # $1 >= $2

node_version_ok() { # REA 7.0.0 engines: ^22.23.4 || ^24.22.1 || >=26.12.1
  local v="${1#v}" M
  M="${v%%.*}"
  case "$M" in
    22) ver_ge "$v" "22.23.4" ;;
    24) ver_ge "$v" "24.22.1" ;;
    ''|*[!0-9]*) return 1 ;;
    *) [ "$M" -ge 26 ] && ver_ge "$v" "26.12.1" ;;
  esac
}

ensure_node() { # user-space Node LTS, checksum verified, no sudo. Puts node, npm, npx in $EES_BIN.
  export PATH="$EES_BIN:$PATH"
  if have node && node_version_ok "$(node --version 2>/dev/null)"; then log "  Node $(node --version) sudah cocok"; return 0; fi
  local major="${EES_NODE_MAJOR:-24}" arch base t f d b
  case "$(uname -m)" in
    x86_64|amd64) arch=x64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) warn "arsitektur $(uname -m) belum didukung untuk Node otomatis"; return 1 ;;
  esac
  base="https://nodejs.org/dist/latest-v${major}.x"
  log "  mengunduh Node v${major} LTS ke $EES_RUNTIME (ruang user, tanpa sudo)"
  if dry; then log "  [dry-run] unduh $base lalu cek SHASUMS256.txt"; return 0; fi
  t="$(mktemp -d)"
  fetch "$base/SHASUMS256.txt" "$t/SHASUMS256.txt" || { warn "gagal mengunduh daftar checksum Node"; return 1; }
  f="$(grep -E "node-v[0-9.]+-linux-${arch}\.tar\.xz\$" "$t/SHASUMS256.txt" | awk '{print $2}' | head -1)"
  [ -n "$f" ] || { warn "nama arsip Node tidak ditemukan"; return 1; }
  fetch "$base/$f" "$t/$f" || { warn "gagal mengunduh $f"; return 1; }
  ( cd "$t" && grep " $f\$" SHASUMS256.txt | sha256sum -c - >/dev/null 2>&1 ) || { warn "checksum Node TIDAK cocok, dibatalkan"; return 1; }
  mkdir -p "$EES_RUNTIME" "$EES_BIN"
  tar -xJf "$t/$f" -C "$EES_RUNTIME" || { warn "gagal mengekstrak Node (butuh xz-utils)"; return 1; }
  d="$EES_RUNTIME/${f%.tar.xz}"
  for b in node npm npx; do [ -e "$d/bin/$b" ] && ln -sfn "$d/bin/$b" "$EES_BIN/$b"; done
  rm -rf "$t"; hash -r 2>/dev/null || true
  node_version_ok "$(node --version 2>/dev/null)" || { warn "Node terpasang tapi versinya di luar rentang"; return 1; }
  log "  Node $(node --version) terpasang (checksum cocok)"
}

npm_cli() { # $1 pinned npm package (name@x.y.z), $2 command it provides. User space, no sudo; linked into $EES_BIN.
  local pkg="$1" bin="$2" prefix="$EES_RUNTIME/npm"
  ensure_node || return 1
  if dry; then log "  [dry-run] npm install -g --prefix $prefix $pkg"; return 0; fi
  mkdir -p "$prefix" "$EES_BIN"
  log "  memasang $pkg ke $prefix (ruang user, tanpa sudo)"
  npm install -g --prefix "$prefix" --no-fund --no-audit "$pkg" >> "$EES_LOG" 2>&1 || { warn "npm install $pkg gagal (lihat $EES_LOG)"; return 1; }
  [ -e "$prefix/bin/$bin" ] || { warn "perintah $bin tidak ada setelah npm install $pkg"; return 1; }
  ln -sfn "$prefix/bin/$bin" "$EES_BIN/$bin"
  hash -r 2>/dev/null || true
}

harness_cli() { # $1 add-on name, $2 pinned npm package, $3 command. Installs the CLI and records the version it reports.
  local name="$1" pkg="$2" bin="$3" v
  npm_cli "$pkg" "$bin" || return 1
  dry && return 0
  v="$("$bin" --version 2>/dev/null | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
  [ -n "$v" ] || { warn "$bin terpasang tapi --version tidak memberi nomor versi"; return 1; }
  [ "$v" = "${pkg##*@}" ] || warn "$bin melaporkan versi $v, pin di addons/pins.env adalah ${pkg##*@}"
  log "  $bin $v siap. Di dalam proyek: ees harness add $name"
  ees_record addon "$name=$v"
}

gh_release_asset() { # $1 owner/repo, $2 tag, $3 asset, $4 destination, $5 expected sha256 (optional)
  fetch "https://github.com/$1/releases/download/$2/$3" "$4" || { warn "gagal mengunduh $3"; return 1; }
  local got; got="$(sha256_of "$4")"
  if [ -n "${5:-}" ]; then
    [ "$got" = "$5" ] || { warn "checksum $3 TIDAK cocok (dapat $got), dibatalkan"; return 1; }
    log "  checksum cocok: $3"
  else
    log "  sha256 $3 = $got (belum dipin)"
  fi
}

ees_record() { # $1 = key (profile|addon|claude|src|version), $2 = value. Keeps $EES_HOME/install.json up to date.
  dry && return 0
  mkdir -p "$EES_HOME"
  python3 - "$EES_HOME/install.json" "$1" "${2:-}" <<'PY' || true
import json, sys, time
path, key, val = sys.argv[1:4]
try:
    d = json.load(open(path))
except Exception:
    d = {}
if key == "addon":
    name = val.split("=", 1)[0]
    d["addons"] = sorted(set(d.get("addons", []) + [name]))
    d.setdefault("addon_versions", {})[name] = val.split("=", 1)[1] if "=" in val else ""
else:
    d[key] = val
d["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
json.dump(d, open(path, "w"), indent=1, sort_keys=True)
PY
}
