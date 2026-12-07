#!/usr/bin/env bash
# CI job "bench": layer L8. Runs every hidden checker again on the solver output stored in bench/results and writes the L8 rows.
# The run was recorded on Debian 13 with LibreOffice 25.2. Page counts depend on the office build and the fonts, so the
# recomputation runs in a debian:13 container with the same office packages and font families.
# Usage: bench.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; mkdir -p "$EV"; chmod 777 "$EV"
docker run --rm -v "$SRC":/src:ro -v "$EV":/ev debian:13 bash /src/tools/ci/bench_in.sh /ev > "$EV/docker.txt" 2>&1
echo "docker rc=$?" >> "$EV/docker.txt"
tail -30 "$EV/docker.txt"
[ -f "$EV/apt.txt" ] && [ "$(wc -c < "$EV/apt.txt")" -gt 20000 ] && { tail -c 8000 "$EV/apt.txt" > "$EV/apt.tail"; mv "$EV/apt.tail" "$EV/apt.txt"; }
exit 0
