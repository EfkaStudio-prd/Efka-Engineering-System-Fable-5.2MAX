#!/usr/bin/env bash
# Runs inside a fresh Ubuntu container. Stage 1 (root): create a normal user with sudo, like a new WSL2 distro.
# Stage 2 (user): run the README one-liner, then check the result. Results go to /ev.
set -u
if [ "$(id -u)" = 0 ] && [ "${EES_STAGE:-}" != "user" ]; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq > /dev/null && apt-get install -y -qq sudo ca-certificates > /dev/null
  useradd -m -s /bin/bash dev && echo 'dev ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/dev
  exec runuser -u dev -- env HOME=/home/dev USER=dev LOGNAME=dev GH_TOKEN="$GH_TOKEN" GITHUB_REPOSITORY="$GITHUB_REPOSITORY" GITHUB_SHA="$GITHUB_SHA" \
    PROFILE="$PROFILE" EXTRA="${EXTRA:-}" TAG="$TAG" EES_STAGE=user bash /in_container.sh
fi
cd "$HOME" || exit 1
J=/ev/l3.jsonl; : > "$J"
T="L3.$TAG"
SRC="$HOME/.ees/src"
{ . /etc/os-release; echo "$PRETTY_NAME"; id; echo "git before: $(command -v git || echo none)"; echo "python3 before: $(command -v python3 || echo none)"; } > /ev/env.txt 2>&1
# README one-liner, private repository variant (token instead of an interactive login)
sudo apt-get update -qq > /dev/null 2>&1; sudo apt-get install -y -qq git > /dev/null 2>&1
git clone -q "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "$SRC" && git -C "$SRC" checkout -q "$GITHUB_SHA"
if [ ! -f "$SRC/tools/ci/lib.sh" ]; then echo '{"id":"'"$T"'.clone","layer":"L3","name":"git clone kit","status":"FAIL","critical":true,"detail":"clone gagal"}' >> "$J"; exit 1; fi
. "$SRC/tools/ci/lib.sh"
rec "$T.clone" "Perintah README: apt install git + git clone ke ~/.ees/src" PASS 1 ""
out="$(sudo bash "$SRC/install.sh" --yes --dry-run 2>&1)"; rc=$?
[ "$rc" != 0 ] && echo "$out" | grep -q "root" && rec "$T.root_refused" "install.sh menolak dijalankan sebagai root" PASS 0 "" || rec "$T.root_refused" "install.sh menolak dijalankan sebagai root" FAIL 0 "rc=$rc $(printf '%s' "$out" | tail -c 200)"
t0=$(date +%s)
# shellcheck disable=SC2086
bash "$SRC/install.sh" --yes --profile "$PROFILE" ${EXTRA:-} > /ev/install1.txt 2>&1; rc1=$?
t1=$(date +%s)
tail -n 80 "$HOME"/.ees/logs/*.log > /ev/install_log_tail.txt 2>&1
export PATH="$HOME/.ees/bin:$HOME/.local/bin:$HOME/.dotnet/tools:$PATH"
ees doctor --json > /ev/doctor_system.json 2> /ev/doctor_system.err
fails="$(python3 -c 'import json,sys; print(" ".join(c["id"] for c in json.load(open(sys.argv[1]))["checks"] if c["status"]=="FAIL"))' /ev/doctor_system.json 2>&1)"
sb="$(python3 -c 'import json,sys; print({c["id"]:c for c in json.load(open(sys.argv[1]))["checks"]}["sys.sandbox"]["status"])' /ev/doctor_system.json 2>&1)"
rec "$T.sandbox_in_container" "Sandbox di dalam container (tergantung izin container, bukan kit)" INFO 0 "sys.sandbox=$sb install_rc=$rc1"
case "$rc1" in
  0) rec "$T.install.rc" "install.sh --yes --profile $PROFILE dari OS kosong: rc 0, $((t1 - t0)) detik" PASS 1 "" ;;
  3) if [ "$fails" = "sys.sandbox" ] && ! grep -q "add-on .* gagal" /ev/install1.txt; then
       rec "$T.install.rc" "install.sh --yes --profile $PROFILE dari OS kosong: terpasang, $((t1 - t0)) detik (sandbox tidak bisa diuji di container ini)" PASS 1 ""
     else rec "$T.install.rc" "install.sh --yes --profile $PROFILE dari OS kosong" FAIL 1 "rc=3 fails=[$fails] $(grep -E 'PERINGATAN|GAGAL|Belum beres' /ev/install1.txt | tail -4)"; fi ;;
  *) rec "$T.install.rc" "install.sh --yes --profile $PROFILE dari OS kosong" FAIL 1 "rc=$rc1 $(tail -5 /ev/install1.txt)" ;;
esac
other="$(echo " $fails " | sed 's/ sys.sandbox / /')"
[ -z "${other// /}" ] && rec "$T.doctor" "ees doctor: tidak ada FAIL selain sandbox container" PASS 1 "" || rec "$T.doctor" "ees doctor: tidak ada FAIL selain sandbox container" FAIL 1 "fails=[$fails]"
ok "$T.claude" "Claude Code terpasang: $(claude --version 2>&1 | head -1)" 1 bash -c '. "$0/lib/common.sh"; ver_ge "$(claude --version | grep -Eo "[0-9]+\.[0-9]+\.[0-9]+" | head -1)" 2.1.314' "$SRC"
ok "$T.deps" "Paket sistem terpasang lewat apt (bwrap, socat, rg, jq, python3, unzip, xz)" 1 bash -c 'for c in bwrap socat rg jq python3 unzip xz git curl; do command -v $c >/dev/null || { echo "missing $c"; exit 1; }; done'
ok "$T.interactive_path" "Terminal baru (bash interaktif) menemukan ees dan claude" 0 bash -ic 'command -v ees && command -v claude'
if [ "$PROFILE" != min ]; then
  ok "$T.node" "Node ruang user terpasang dengan checksum cocok: $(node --version 2>&1)" 0 bash -c '. "$0/lib/common.sh"; node_version_ok "$(node --version)" && grep -q "checksum cocok\|sudah cocok" /ev/install1.txt' "$SRC"
  ok "$T.rea" "REA 7.0.0 siap dipakai" 0 bash -c '[ "$(npx -y rea-agents@7.0.0 --version < /dev/null 2>/dev/null | tail -1)" = 7.0.0 ]'
fi
git config --global user.email "ees-ci@example.invalid"; git config --global user.name "EES CI"
ok "$T.new" "ees new membuat proyek" 1 ees new "$HOME/demo"
( cd "$HOME/demo" && ees selftest > /ev/selftest.txt 2>&1 )
ok "$T.selftest" "ees selftest: $(tail -1 /ev/selftest.txt)" 1 grep -q "ALL PASS" /ev/selftest.txt
( cd "$HOME/demo" && ees doctor --json > /ev/doctor_project.json 2>&1 )
ok "$T.project.guardrails" "ees doctor proyek: guardrail, hook utuh dan selftest PASS" 1 python3 -c 'import json,sys; c={x["id"]:x["status"] for x in json.load(open(sys.argv[1]))["checks"]}; sys.exit(0 if all(c.get(k)=="PASS" for k in ("proj.guardrails","proj.hooks_intact","proj.selftest","proj.manifest")) else 1)' /ev/doctor_project.json
# shellcheck disable=SC2086
bash "$SRC/install.sh" --yes --profile "$PROFILE" ${EXTRA:-} > /ev/install2.txt 2>&1; rc2=$?
n="$(grep -c '>>> EES Fable MAX >>>' "$HOME/.bashrc")"
[ "$rc2" = "$rc1" ] && [ "$n" = 1 ] && rec "$T.idempotent" "install.sh kedua kali: hasil sama, blok PATH tetap satu" PASS 0 "" || rec "$T.idempotent" "install.sh kedua kali: hasil sama, blok PATH tetap satu" FAIL 0 "rc1=$rc1 rc2=$rc2 blok=$n"
if [ "$PROFILE" = max ]; then J=/ev/l4.jsonl; : > "$J"; TAG="$TAG" bash "$SRC/tools/ci/addons_smoke.sh" /ev; J=/ev/l3.jsonl; fi
bash "$SRC/install.sh" --uninstall > /ev/uninstall_machine.txt 2>&1
ok "$T.uninstall" "install.sh --uninstall: blok PATH dan perintah ees hilang" 0 bash -c '! grep -q "EES Fable MAX" "$HOME/.bashrc" && [ ! -e "$HOME/.local/bin/ees" ]'
exit 0
