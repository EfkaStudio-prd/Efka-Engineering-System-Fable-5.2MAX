#!/usr/bin/env bash
# CI job "live": the real one-command install on a clean runner (L3), then the real Claude Code CLI with a scripted
# model inside a fresh project (L5), then MCP servers inside real sessions (L4). Usage: live.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; mkdir -p "$EV"; J="$EV/l3.jsonl"; : > "$J"
. "$SRC/tools/ci/lib.sh"
T="L3.live"
{ . /etc/os-release; echo "$PRETTY_NAME"; uname -r; nproc; free -m | sed -n 2p; echo "claude before: $(command -v claude || echo none)";
  echo "bwrap before: $(command -v bwrap || echo none)"; echo "userns sysctl: $(cat /proc/sys/kernel/apparmor_restrict_unprivileged_userns 2>/dev/null)"; } > "$EV/env.txt" 2>&1

t0=$(date +%s)
bash "$SRC/install.sh" --yes --profile std > "$EV/install1.txt" 2>&1; rc1=$?
t1=$(date +%s)
[ "$rc1" = 0 ] && rec "$T.install.rc" "install.sh --yes (profil std) selesai rc 0 di runner bersih, $((t1 - t0)) detik" PASS 1 "" \
  || rec "$T.install.rc" "install.sh --yes (profil std) selesai rc 0 di runner bersih" FAIL 1 "rc=$rc1 $(tail -5 "$EV/install1.txt")"
export PATH="$HOME/.ees/bin:$HOME/.local/bin:$PATH"
tail -n 60 "$HOME"/.ees/logs/*.log > "$EV/install_log_tail.txt" 2>&1
if bwrap --ro-bind / / --dev /dev --proc /proc --unshare-net true > /dev/null 2>&1; then
  rec "$T.sandbox_fix" "bubblewrap jalan setelah installer (profil AppArmor resmi dipasang kalau Ubuntu membatasi user namespace)" PASS 1 "$(grep -i apparmor "$EV/install1.txt" | tail -2)"
else
  rec "$T.sandbox_fix" "bubblewrap jalan setelah installer (profil AppArmor resmi dipasang kalau Ubuntu membatasi user namespace)" FAIL 1 "$(grep -i -B1 -A2 'apparmor\|sandbox' "$EV/install1.txt" | tail -6)"
  sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0 > /dev/null 2>&1   # CI-only fallback so the remaining suites can still run
fi
claude --version > "$EV/claude_version.txt" 2>&1
ok "$T.claude" "Claude Code terpasang dari installer resmi: $(head -1 "$EV/claude_version.txt")" 1 bash -c '. "$0/lib/common.sh"; ver_ge "$(claude --version | grep -Eo "[0-9]+\.[0-9]+\.[0-9]+" | head -1)" 2.1.314' "$SRC"
( cd "$HOME" && ees doctor --json > "$EV/doctor_system.json" 2> "$EV/doctor_system.err" ); drc=$?
dq() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); c={x["id"]:x for x in d["checks"]}; print(c.get(sys.argv[2],{}).get("status","MISSING"))' "$1" "$2" 2>/dev/null; }
[ "$drc" = 0 ] && rec "$T.doctor" "ees doctor: mesin SIAP (nol FAIL)" PASS 1 "" || rec "$T.doctor" "ees doctor: mesin SIAP (nol FAIL)" FAIL 1 "$(python3 -c 'import json,sys; print([c["id"]+": "+c["detail"] for c in json.load(open(sys.argv[1]))["checks"] if c["status"]=="FAIL"])' "$EV/doctor_system.json" 2>&1)"
for c in sys.sandbox sys.bwrap sys.socat sys.node sys.claude; do
  s="$(dq "$EV/doctor_system.json" "$c")"
  [ "$s" = PASS ] && rec "$T.doctor.${c#sys.}" "ees doctor: $c PASS" PASS 1 "" || rec "$T.doctor.${c#sys.}" "ees doctor: $c PASS" FAIL 1 "status=$s"
done
ok "$T.rea" "Add-on re tercatat dan REA 7.0.0 siap" 0 bash -c 'grep -q "\"re\"" "$HOME/.ees/install.json" && [ "$(npx -y rea-agents@7.0.0 --version < /dev/null 2>/dev/null | tail -1)" = 7.0.0 ]'
t0=$(date +%s)
bash "$SRC/install.sh" --yes --profile std > "$EV/install2.txt" 2>&1; rc2=$?
t1=$(date +%s)
n="$(grep -c '>>> EES Fable MAX >>>' "$HOME/.bashrc")"
[ "$rc2" = 0 ] && [ "$n" = 1 ] && rec "$T.idempotent" "install.sh kedua kali: rc 0, blok PATH tetap satu, $((t1 - t0)) detik" PASS 0 "" \
  || rec "$T.idempotent" "install.sh kedua kali: rc 0, blok PATH tetap satu" FAIL 0 "rc=$rc2 blok=$n"
ok "$T.interactive_path" "Terminal baru (bash interaktif) menemukan ees dan claude" 0 bash -ic 'command -v ees && command -v claude'

git config --global user.email >/dev/null 2>&1 || { git config --global user.email "ees-ci@example.invalid"; git config --global user.name "EES CI"; }
P="$HOME/ees-ci/proj"; rm -rf "$HOME/ees-ci"; mkdir -p "$HOME/ees-ci"
ok "$T.new" "ees new membuat proyek" 1 ees new "$P"
( cd "$P" && ees doctor --json > "$EV/doctor_project.json" 2>&1 ); prc=$?
[ "$prc" = 0 ] && rec "$T.project.doctor" "ees doctor di proyek baru: SIAP" PASS 1 "" || rec "$T.project.doctor" "ees doctor di proyek baru: SIAP" FAIL 1 "$(grep -B2 -A3 FAIL "$EV/doctor_project.json" | head -20)"
( cd "$P" && ees selftest > "$EV/selftest.txt" 2>&1 )
ok "$T.project.selftest" "ees selftest di proyek baru: $(tail -1 "$EV/selftest.txt")" 1 grep -q "ALL PASS" "$EV/selftest.txt"
( cd "$P" && timeout 90 claude doctor < /dev/null > "$EV/claude_doctor.txt" 2>&1 ); echo "claude doctor rc=$?" >> "$EV/claude_doctor.txt"
if grep -Eqi 'invalid setting|validation error|failed to parse|unknown (key|field)' "$EV/claude_doctor.txt"; then
  rec "$T.claude_doctor" "claude doctor tidak menemukan kesalahan di settings kit" FAIL 1 "$(grep -Ei 'invalid|validation|parse|unknown' "$EV/claude_doctor.txt" | head -5)"
else
  rec "$T.claude_doctor" "claude doctor tidak menemukan kesalahan di settings kit" PASS 1 ""
fi
( cd "$P" && timeout 60 claude plugin validate .claude < /dev/null > "$EV/plugin_validate.txt" 2>&1 ); rec "$T.plugin_validate" "claude plugin validate .claude" INFO 0 "rc=$? $(head -c 300 "$EV/plugin_validate.txt")"

python3 "$SRC/tools/harness.py" --project "$P" --out "$EV/harness" --kit "$SRC" > "$EV/harness.txt" 2>&1; echo "harness rc=$?" >> "$EV/rc.txt"
python3 "$SRC/tools/harness.py" --project "$P" --out "$EV/harness-re" --kit "$SRC" --only mcp-re --layer L4 > "$EV/harness_re.txt" 2>&1; echo "harness-re rc=$?" >> "$EV/rc.txt"
J="$EV/l4.jsonl"; : > "$J"
PROBE_TIMEOUT=180 python3 "$SRC/tools/mcp_probe.py" -- npx -y rea-agents@7.0.0 mcp > "$EV/probe_rea.json" 2>&1
n="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("tool_count",0))' "$EV/probe_rea.json" 2>/dev/null || echo 0)"
[ "${n:-0}" -ge 200 ] && rec "L4.live.rea.probe" "REA menjawab initialize dan tools/list ($n tool)" PASS 0 "" || rec "L4.live.rea.probe" "REA menjawab initialize dan tools/list" FAIL 0 "tool_count=$n $(tail -c 300 "$EV/probe_rea.json")"
( cd "$P" && ees add browser --yes > "$EV/add_browser.txt" 2>&1 ); brc=$?
[ "$brc" = 0 ] && rec "L4.live.browser.install" "ees add browser di runner: rc 0, .mcp.json proyek terisi" PASS 0 "" || rec "L4.live.browser.install" "ees add browser di runner" FAIL 0 "rc=$brc $(tail -4 "$EV/add_browser.txt")"
grep -q playwright "$P/.mcp.json" 2>/dev/null || rec "L4.live.browser.mcpjson" ".mcp.json proyek memuat server playwright" FAIL 0 "$(cat "$P/.mcp.json" 2>&1 | head -5)"
python3 "$SRC/tools/harness.py" --project "$P" --out "$EV/harness-web" --kit "$SRC" --only web --layer L4 > "$EV/harness_web.txt" 2>&1; echo "harness-web rc=$?" >> "$EV/rc.txt"

J="$EV/l3.jsonl"
P2="$HOME/ees-ci/proj2"; ees new "$P2" > /dev/null 2>&1; echo "my work" > "$P2/mine.txt"
( cd "$P2" && ees uninstall --yes > "$EV/uninstall_project.txt" 2>&1 )
ok "$T.uninstall.project" "ees uninstall --yes: file kit hilang, file user tetap" 0 bash -c '[ ! -e "$0/.claude/hooks" ] && [ ! -e "$0/AGENTS.md" ] && [ -f "$0/mine.txt" ]' "$P2"
bash "$SRC/install.sh" --uninstall > "$EV/uninstall_machine.txt" 2>&1
ok "$T.uninstall.machine" "install.sh --uninstall: blok PATH dan perintah ees hilang, Claude Code tetap ada" 0 bash -c '! grep -q "EES Fable MAX" "$HOME/.bashrc" && [ ! -e "$HOME/.local/bin/ees" ] && [ -x "$HOME/.local/bin/claude" ]'
cat "$EV/rc.txt"
exit 0
