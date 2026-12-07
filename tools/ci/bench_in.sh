#!/usr/bin/env bash
# Runs inside the debian:13 container started by bench.sh. The source tree is mounted read-only at /src.
# Usage: bench_in.sh <evidence dir>
set -u
EV="$1"
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 HOME=/tmp/home
mkdir -p "$HOME"
apt-get update -qq > "$EV/apt.txt" 2>&1
apt-get install -y -qq --no-install-recommends python3 libreoffice-writer libreoffice-calc libreoffice-impress \
  python3-docx python3-pptx python3-openpyxl fonts-liberation fonts-dejavu fonts-noto-core fonts-freefont-ttf fonts-urw-base35 >> "$EV/apt.txt" 2>&1
echo "apt rc=$?" > "$EV/env.txt"
{ . /etc/os-release; echo "$PRETTY_NAME"; python3 --version; soffice --version | head -1
  python3 -c 'import docx, pptx, openpyxl; print("python-docx", getattr(docx, "__version__", "?"), "python-pptx", pptx.__version__, "openpyxl", openpyxl.__version__)'
  fc-list : family | sort -u | wc -l
} >> "$EV/env.txt" 2>&1
python3 /src/bench/bench.py selftest --out "$EV/selftest.json" > "$EV/selftest.txt" 2>&1; echo "selftest rc=$?" >> "$EV/env.txt"
python3 /src/bench/bench.py score --selftest "$EV/selftest.json" --out "$EV/l8.jsonl" --summary "$EV/SUMMARY.md" > "$EV/score.txt" 2>&1; echo "score rc=$?" >> "$EV/env.txt"
cat "$EV/env.txt"; tail -3 "$EV/selftest.txt"; cat "$EV/score.txt"
chmod -R a+rwX "$EV" 2>/dev/null
exit 0
