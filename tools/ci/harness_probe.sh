#!/usr/bin/env bash
# CI job "harness": observations with the real programs of other coding agents, without a model and without a login.
# Every row is INFO. They show what an installed CLI does with an EES project; they are not part of the score.
# Usage: harness_probe.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; mkdir -p "$EV"; J="$EV/l7.jsonl"
. "$SRC/tools/ci/lib.sh"
export EES_HOME="$HOME/.ees" EES_LOG="$EV/install.log" EES_YES=1 DISABLE_TELEMETRY=1 DO_NOT_TRACK=1
: > "$EES_LOG"
W="$(mktemp -d)"
python3 "$SRC/bin/ees" new "$W/proj" --no-git > "$EV/new.txt" 2>&1
( cd "$W/proj" && python3 "$SRC/bin/ees" harness add all > "$EV/add_all.txt" 2>&1; python3 "$SRC/bin/ees" harness status > "$EV/status.txt" 2>&1 )
n="$(ls "$W/proj/.agents/skills" 2>/dev/null | wc -l)"
rec "L7.probe.project" "Proyek uji: ees new lalu ees harness add all ($n skill di .agents/skills)" INFO 0 "$(tr '\n' ' ' < "$EV/status.txt")"
export PATH="$EES_HOME/bin:$PATH"
. "$SRC/addons/pins.env"
for a in gemini codex opencode copilot; do
  EES_ROOT="$SRC" bash "$SRC/addons/$a.sh" > "$EV/addon_$a.txt" 2>&1; rc=$?
  v="$(timeout 30 "$a" --version < /dev/null 2>&1 | head -1 | cut -c1-80)"
  case "$a" in gemini) pkg="$GEMINI_PKG" ;; codex) pkg="$CODEX_PKG" ;; opencode) pkg="$OPENCODE_PKG" ;; *) pkg="$COPILOT_PKG" ;; esac
  latest="$(timeout 60 npm view "${pkg%@*}" version 2>&1 | tail -1 | cut -c1-60)"
  rec "L7.probe.$a.install" "$a: add-on memasang CLI lewat npm (rc=$rc)" INFO 0 "pin: $pkg | versi terpasang: $v | terbaru di npm: $latest | $(tail -2 "$EV/addon_$a.txt" | tr '\n' ' ')"
done
cd "$W/proj" || exit 0
total="$(ls .claude/skills | wc -l)"
probe() { # $1 id, $2 name, rest = command. Counts how many EES skill names the output mentions.
  local id="$1" name="$2" out rc k=0 s; shift 2
  out="$(timeout 90 "$@" < /dev/null 2>&1 | head -c 20000)"; rc=$?
  printf '%s\n' "$out" > "$EV/$(printf '%s' "$id" | tr '.' '_').txt"
  for s in .claude/skills/*/; do s="$(basename "$s")"; printf '%s' "$out" | grep -q -- "$s" && k=$((k + 1)); done
  rec "$id" "$name" INFO 0 "rc=$rc, menyebut $k dari $total nama skill EES | $(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)"
}
probe L7.probe.gemini.skills "gemini skills list --all di proyek EES (tanpa model, tanpa login)" gemini skills list --all
probe L7.probe.copilot.skills "copilot skill list di proyek EES" copilot skill list
probe L7.probe.opencode.skills "opencode debug skill di proyek EES" opencode debug skill
probe L7.probe.opencode.config "opencode debug config di proyek EES (apakah aturan izin terbaca)" opencode debug config
probe L7.probe.codex.help "codex --help (adakah perintah daftar skill atau hook tanpa model)" codex --help
rm -rf "$W"
for f in "$EV"/*.txt "$EV"/*.log; do [ -f "$f" ] && [ "$(wc -c < "$f")" -gt 30000 ] && { tail -c 12000 "$f" > "$f.tail"; mv "$f.tail" "$f"; }; done
exit 0
