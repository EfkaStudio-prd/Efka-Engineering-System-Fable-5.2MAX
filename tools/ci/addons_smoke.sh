#!/usr/bin/env bash
# Smoke-test every installed add-on with a real task, not only a version flag. Usage: TAG=x addons_smoke.sh <evidence dir>
set -u
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
EV="$1"; J="${J:-$EV/l4.jsonl}"
. "$SRC/tools/ci/lib.sh"
. "$SRC/lib/common.sh"
. "$SRC/addons/pins.env"
export PATH="$HOME/.ees/bin:$HOME/.local/bin:$HOME/.dotnet/tools:$PATH" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
T="L4.${TAG:-x}"
W="$(mktemp -d)"
cat "$HOME/.ees/install.json" > "$EV/install.json" 2>&1
ok "$T.node" "node: Node ruang user dalam rentang REA ($(node --version 2>&1))" 0 node_version_ok "$(node --version 2>/dev/null)"
PROBE_TIMEOUT=240 python3 "$SRC/tools/mcp_probe.py" -- npx -y "$REA_PKG" mcp > "$EV/probe_rea.json" 2>&1
n="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("tool_count",0))' "$EV/probe_rea.json" 2>/dev/null || echo 0)"
[ "${n:-0}" -ge 200 ] && rec "$T.re" "re: REA menjawab initialize dan tools/list ($n tool)" PASS 0 "" || rec "$T.re" "re: REA menjawab initialize dan tools/list" FAIL 0 "tool_count=$n $(tail -c 300 "$EV/probe_rea.json")"
mkdir -p "$W/web" && echo '<html><head><title>EES Test Page</title></head><body><h1>EES browser check OK</h1></body></html>' > "$W/web/index.html"
( cd "$W/web" && python3 -m http.server 18766 --bind 127.0.0.1 > /dev/null 2>&1 & echo $! > "$W/web.pid" )
sleep 1
PROBE_TIMEOUT=240 python3 "$SRC/tools/mcp_probe.py" --call browser_navigate '{"url":"http://127.0.0.1:18766/"}' -- npx -y "$PLAYWRIGHT_MCP_PKG" --browser chromium --headless --isolated > "$EV/probe_browser.json" 2>&1
kill "$(cat "$W/web.pid")" 2>/dev/null
grep -q "EES Test Page" "$EV/probe_browser.json" && rec "$T.browser" "browser: Playwright MCP membuka halaman lokal dengan Chromium dan membaca isinya" PASS 0 "" \
  || rec "$T.browser" "browser: Playwright MCP membuka halaman lokal dengan Chromium dan membaca isinya" FAIL 0 "$(tr '\n' ' ' < "$EV/probe_browser.json" | tail -c 500)"
( cd "$W" && dotnet new classlib -n EesProbe -o p > "$EV/dotnet_build.txt" 2>&1 && dotnet build p -c Release -o "$W/out" >> "$EV/dotnet_build.txt" 2>&1 && ilspycmd "$W/out/EesProbe.dll" > "$EV/ilspy_out.txt" 2>&1 )
grep -q "class Class1" "$EV/ilspy_out.txt" 2>/dev/null && rec "$T.dotnet" "dotnet: ilspycmd mendekompilasi DLL uji menjadi C# ($(ilspycmd --version 2>&1 | head -1))" PASS 0 "" \
  || rec "$T.dotnet" "dotnet: ilspycmd mendekompilasi DLL uji menjadi C#" FAIL 0 "$(tail -c 300 "$EV/dotnet_build.txt" 2>/dev/null) $(head -c 200 "$EV/ilspy_out.txt" 2>/dev/null)"
printf 'meta:\n  id: ees_probe\n  endian: le\nseq:\n  - id: magic\n    contents: [0x45, 0x45, 0x53]\n  - id: version\n    type: u2\n' > "$W/ees_probe.ksy"
kaitai-struct-compiler -t python --outdir "$W/ksc" "$W/ees_probe.ksy" > "$EV/kaitai.txt" 2>&1
[ -f "$W/ksc/ees_probe.py" ] && rec "$T.kaitai" "kaitai: .ksy uji dikompilasi jadi parser Python ($(kaitai-struct-compiler --version 2>&1 | head -1))" PASS 0 "" \
  || rec "$T.kaitai" "kaitai: .ksy uji dikompilasi jadi parser Python" FAIL 0 "$(tail -c 300 "$EV/kaitai.txt")"
v="$(jadx --version 2>&1 | tail -1)"
[ "$v" = "${JADX_TAG#v}" ] && rec "$T.android" "android: jadx $v jalan dengan JDK" PASS 0 "" || rec "$T.android" "android: jadx ${JADX_TAG#v} jalan dengan JDK" FAIL 0 "$v"
ok "$T.gh" "gh: GitHub CLI terpasang ($(gh --version 2>&1 | head -1))" 0 gh --version
if grep -q '"native"' "$HOME/.ees/install.json" 2>/dev/null; then
  mkdir -p "$W/gh"
  timeout 600 ghidra-headless "$W/gh" smoke -import /bin/true -noanalysis > "$EV/ghidra.txt" 2>&1; grc=$?
  [ "$grc" = 0 ] && rec "$T.native" "native: Ghidra headless mengimpor biner uji" PASS 0 "" || rec "$T.native" "native: Ghidra headless mengimpor biner uji" FAIL 0 "rc=$grc $(tail -c 300 "$EV/ghidra.txt")"
else
  rec "$T.native" "native: Ghidra terpasang" FAIL 0 "add-on native tidak tercatat di install.json; $(grep -A3 'Add-on: native' "$EV/install1.txt" 2>/dev/null | tail -3)"
fi
for f in "$EV"/*.txt "$EV"/*.json; do [ -f "$f" ] && [ "$(wc -c < "$f")" -gt 40000 ] && { tail -c 20000 "$f" > "$f.tail"; mv "$f.tail" "$f"; }; done
rm -rf "$W"
exit 0
