#!/usr/bin/env bash
# Helpers for CI scripts: record check results as JSON lines without needing python. Source this file. Needs $J (output file).
rec() { # $1 id, $2 name, $3 PASS|FAIL|INFO, $4 critical 0|1, $5 detail
  local d="${5:-}" n="${2:-}"
  d="$(printf '%s' "$d" | tr '\n\t' '  ' | tr -d '\000-\037' | cut -c1-600)"
  d="${d//\\/\\\\}"; d="${d//\"/\\\"}"; n="${n//\\/\\\\}"; n="${n//\"/\\\"}"
  printf '{"id":"%s","layer":"%s","name":"%s","status":"%s","critical":%s,"detail":"%s"}\n' \
    "$1" "${1%%.*}" "$n" "$3" "$([ "${4:-0}" = 1 ] && echo true || echo false)" "$d" >> "$J"
  printf '%-5s %s  %s %s\n' "$3" "$1" "$n" "${d:0:160}"
}
ok() { # $1 id, $2 name, $3 critical, rest = command. PASS when the command succeeds.
  local id="$1" name="$2" crit="$3" out rc; shift 3
  out="$("$@" 2>&1)"; rc=$?
  if [ "$rc" = 0 ]; then rec "$id" "$name" PASS "$crit" ""; else rec "$id" "$name" FAIL "$crit" "rc=$rc $(printf '%s' "$out" | tail -c 400)"; fi
  return "$rc"
}
