#!/usr/bin/env bash
# Push a results folder to the ci-evidence branch (runs/<sha7>/<name>/ and latest/<name>/). Retries on a push race.
# Usage: push_evidence.sh <results dir> <name>     Needs GH_TOKEN, GITHUB_REPOSITORY, GITHUB_SHA.
# EES_SHA, when set, names the commit that was tested (the ingest job may have added one on top of GITHUB_SHA).
set -u
RES="$(cd "$1" && pwd)"; NAME="$2"
SHA="${EES_SHA:-$GITHUB_SHA}"; SHA7="${SHA:0:7}"
W="$(mktemp -d)"; cd "$W" || exit 1
git init -q
git remote add origin "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
for attempt in 1 2 3 4 5 6; do
  if git fetch -q --depth=1 origin ci-evidence 2>/dev/null; then
    git checkout -q -f -B ci-evidence FETCH_HEAD
  else
    git checkout -q --orphan ci-evidence 2>/dev/null || true
  fi
  D="runs/${SHA7}/${NAME}"
  rm -rf "$D" "latest/${NAME}"; mkdir -p "$D" "latest/${NAME}"
  cp -r "$RES"/. "$D"/; cp -r "$RES"/. "latest/${NAME}"/
  printf '{"sha":"%s","run_id":"%s","run_attempt":"%s","name":"%s","time":"%s"}\n' \
    "$SHA" "${GITHUB_RUN_ID:-}" "${GITHUB_RUN_ATTEMPT:-}" "$NAME" "$(date -u +%FT%TZ)" > "$D/_meta.txt"
  cp "$D/_meta.txt" "latest/${NAME}/_meta.txt"
  git add -A
  git -c user.name="ees-ci" -c user.email="ees-ci@users.noreply.github.com" commit -q -m "evidence ${NAME} ${SHA7} run ${GITHUB_RUN_ID:-0}" || true
  if git push -q origin HEAD:ci-evidence 2>/dev/null; then echo "evidence pushed: ${NAME} (attempt $attempt)"; exit 0; fi
  sleep $((attempt * 4))
done
echo "evidence push FAILED: ${NAME}"; exit 1
