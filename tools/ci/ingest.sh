#!/usr/bin/env bash
# CI job "ingest": bring changes into the tree and commit them to main. Writes the commit every later job has to
# test to the step output "sha". Three request files, all in inbox/, all removed again by this job:
#   relay.json  {"url": "<short-lived link>", "sha256": "<hex>"}   a kit archive that is downloaded
#   kit.zip     a kit archive uploaded by hand; kit.sha256 (optional) holds its checksum
#   edits.json  [{"path": "...", "old": "...", "new": "..."}]      exact text replacements, each must match once
# The link is never written to the evidence. An archive must not contain .github/ (the CI token may not change
# workflow files) and has the repository root as its top level. Edits are applied after the archive.
# Usage: ingest.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; mkdir -p "$EV"
REQ="$SRC/inbox/relay.json"
LOCAL="$SRC/inbox/kit.zip"
EDITS="$SRC/inbox/edits.json"
LOG="$EV/ingest.txt"; : > "$LOG"
finish() { echo "sha=$1" >> "${GITHUB_OUTPUT:-/dev/null}"; echo "tested commit: $1" >> "$LOG"; cat "$LOG"; }
fail() { echo "INGEST FAILED: $1" >> "$LOG"; finish "${GITHUB_SHA:-unknown}"; exit 1; }
if [ ! -f "$REQ" ] && [ ! -f "$LOCAL" ] && [ ! -f "$EDITS" ]; then
  echo "no request file in inbox/: nothing to ingest" >> "$LOG"; finish "${GITHUB_SHA:-unknown}"; exit 0
fi
T="$(mktemp -d)"; got="none"
if [ -f "$LOCAL" ]; then
  cp "$LOCAL" "$T/kit.zip"
  want=""
  if [ -f "$SRC/inbox/kit.sha256" ]; then want="$(tr -d ' \r\n\t' < "$SRC/inbox/kit.sha256" | cut -c1-64)"; fi
  got="$(sha256sum "$T/kit.zip" | awk '{print $1}')"
  {
    echo "archive taken from inbox/kit.zip bytes=$(wc -c < "$T/kit.zip")"
    echo "sha256 wanted ${want:-(no inbox/kit.sha256, not checked)}"
    echo "sha256 got    $got"
  } >> "$LOG"
  if [ -n "$want" ] && [ "$got" != "$want" ]; then fail "the checksum of inbox/kit.zip differs from inbox/kit.sha256"; fi
elif [ -f "$REQ" ]; then
  field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], ""))' "$REQ" "$1" 2>/dev/null; }
  url="$(field url)"; want="$(field sha256)"
  code="$(curl -sSL --retry 3 --retry-delay 3 --max-time 600 -o "$T/kit.zip" -w '%{http_code}' "$url" 2> "$T/curl.err")"; rc=$?
  got="$(sha256sum "$T/kit.zip" 2>/dev/null | awk '{print $1}')"
  {
    echo "download rc=$rc http=$code bytes=$(wc -c < "$T/kit.zip" 2>/dev/null || echo 0)"
    echo "sha256 wanted $want"
    echo "sha256 got    $got"
    sed -E 's#https?://[^ ]+#<link>#g' "$T/curl.err" | tail -3
  } >> "$LOG"
  if [ "$rc" != 0 ] || [ -z "$want" ] || [ "$got" != "$want" ]; then
    fail "the archive was not downloaded or its checksum differs"
  fi
fi
if [ -f "$T/kit.zip" ]; then
  if unzip -Z1 "$T/kit.zip" 2>/dev/null | grep -q -E '^(\.github/|\.git/|/|.*\.\./)'; then
    fail "the archive holds .github/, .git/, an absolute path or a path with .."
  fi
  if ! ( cd "$SRC" && unzip -q -o "$T/kit.zip" ) >> "$LOG" 2>&1; then
    fail "unzip"
  fi
fi
cd "$SRC" || exit 1
if [ -f "$EDITS" ]; then
  if ! python3 - "$EDITS" >> "$LOG" 2>&1 <<'PY'
import json, os, sys
edits = json.load(open(sys.argv[1], encoding="utf-8"))
todo = []
for e in edits:
    path, old, new = e["path"], e["old"], e["new"]
    parts = path.split("/")
    if path.startswith("/") or ".." in parts or parts[0] in (".github", ".git", "inbox") or not os.path.isfile(path):
        sys.exit("edit refused, bad path: %s" % path)
    text = open(path, encoding="utf-8", newline="").read()
    for p, t in todo:
        if p == path:
            text = t
    if text.count(old) != 1:
        sys.exit("edit refused, the old text occurs %d times in %s" % (text.count(old), path))
    todo = [(p, t) for p, t in todo if p != path] + [(path, text.replace(old, new))]
for path, text in todo:
    open(path, "w", encoding="utf-8", newline="").write(text)
print("edits applied: %d in %d files: %s" % (len(edits), len(todo), ", ".join(p for p, _ in todo)))
PY
  then fail "inbox/edits.json could not be applied; nothing was committed"; fi
fi
git config core.fileMode false
for f in inbox/relay.json inbox/kit.zip inbox/kit.sha256 inbox/edits.json; do
  git rm -q --cached "$f" 2>/dev/null
  rm -f "$f"
done
rmdir inbox 2>/dev/null
git add -A
# core.fileMode is off so that the modes of existing files stay as they are; files that the archive marks executable
# get the executable bit in the index explicitly
git ls-files -z | while IFS= read -r -d '' f; do
  if [ -f "$f" ] && [ -x "$f" ]; then git update-index --chmod=+x -- "$f"; fi
done
git -c user.name="ees-ci" -c user.email="ees-ci@users.noreply.github.com" commit -q -m "ingest: archive ${got:0:12} and edits applied by CI" >> "$LOG" 2>&1 \
  || echo "nothing new to commit" >> "$LOG"
if ! git push -q origin HEAD:main >> "$LOG" 2>&1; then
  fail "push to main"
fi
echo "files in tree: $(git ls-files | wc -l)" >> "$LOG"
finish "$(git rev-parse HEAD)"
