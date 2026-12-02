"""L1: guard hooks (fixtures, exit codes, fail closed, session memory)."""
import json
import os
import shutil
import time

from common import EES, FX, HOOKS, TMP, check, env_for, load_guard, new_home, sh, stubs


def l1():
    g = load_guard()
    rows = [json.loads(x) for x in open(os.path.join(FX, "guard_bash.jsonl"), encoding="utf-8") if x.strip()]
    missB = [c for e, c in rows if e == "B" and g.check_bash(c) is None]
    missA = ["%r -> %s" % (c, g.check_bash(c)) for e, c in rows if e == "A" and g.check_bash(c) is not None]
    nB, nA = sum(1 for e, _ in rows if e == "B"), sum(1 for e, _ in rows if e == "A")
    check("L1.bash.block", "Guard bash: %d perintah berbahaya diblok" % nB, nB >= 150 and not missB, "lolos: %r" % missB[:8], True)
    check("L1.bash.allow", "Guard bash: %d perintah wajar tidak diblok" % nA, nA >= 60 and not missA, "salah blok: %r" % missA[:8])
    P, H = os.path.join(TMP, "fxproj"), os.path.join(TMP, "fxhome")
    os.makedirs(os.path.join(P, ".claude"), exist_ok=True)
    os.makedirs(H, exist_ok=True)
    open(os.path.join(P, ".claude", "settings.json"), "w").write("{}")
    if not os.path.lexists(os.path.join(P, "link-to-settings")):
        os.symlink(os.path.join(P, ".claude", "settings.json"), os.path.join(P, "link-to-settings"))
    frows = [json.loads(x) for x in open(os.path.join(FX, "guard_files.jsonl"), encoding="utf-8") if x.strip()]
    fB, fA = [], []
    for row in frows:
        e, tool, path = row[:3]
        r = g.check_file(tool, path.replace("{P}", P).replace("{H}", H), P, P, H)
        if e == "B" and r is None:
            fB.append("%s %s" % (tool, path))
        if e == "A" and r is not None:
            fA.append("%s %s -> %s" % (tool, path, r))
    nfB, nfA = sum(1 for r in frows if r[0] == "B"), sum(1 for r in frows if r[0] == "A")
    check("L1.files.block", "Guard file: %d akses rahasia atau path terlindungi diblok" % nfB, nfB >= 30 and not fB, "lolos: %r" % fB[:8], True)
    check("L1.files.allow", "Guard file: %d akses wajar tidak diblok" % nfA, nfA >= 18 and not fA, "salah blok: %r" % fA[:8])

    wrap = os.path.join(HOOKS, "guard.sh")
    env = dict(os.environ, CLAUDE_PROJECT_DIR=P)

    def hook(mode, payload, e=None, w=wrap):
        return sh(["bash", w, mode], inp=payload, env=e or env, cwd=P, timeout=30)
    cases = [
        ("allow", "bash", '{"tool_name":"Bash","tool_input":{"command":"git status"}}', 0),
        ("block", "bash", '{"tool_name":"Bash","tool_input":{"command":"git push --force origin main"}}', 2),
        ("garbage", "bash", "this is not json", 2),
        ("empty-stdin", "bash", "", 2),
        ("empty-object", "bash", "{}", 2),
        ("no-command", "bash", '{"tool_input":{}}', 2),
        ("input-not-object", "bash", '{"tool_input":"x"}', 2),
        ("array", "bash", "[1,2]", 2),
        ("files-block-write", "files", '{"tool_name":"Write","tool_input":{"file_path":".env"}}', 2),
        ("files-block-read", "files", '{"tool_name":"Read","tool_input":{"file_path":"%s/.env"}}' % P, 2),
        ("files-allow", "files", '{"tool_name":"Read","tool_input":{"file_path":"README.md"}}', 0),
        ("files-notebook", "files", '{"tool_name":"NotebookEdit","tool_input":{"notebook_path":".claude/hooks/x.ipynb"}}', 2),
        ("files-garbage", "files", "garbage", 2),
        ("files-no-path", "files", '{"tool_name":"Write","tool_input":{}}', 2),
        ("format-garbage", "format", "garbage", 0),
        ("format-missing-file", "format", '{"tool_input":{"file_path":"/nonexistent/x.py"}}', 0),
        ("session-garbage", "session", "garbage", 0),
        ("unknown-mode", "whatever", "{}", 0),
    ]
    bad = []
    for name, mode, payload, want in cases:
        rc, out, err = hook(mode, payload)
        if rc != want or (want == 2 and "EES guard" not in err):
            bad.append("%s: rc=%s want=%s err=%s" % (name, rc, want, err[:80]))
    check("L1.wrapper.exitcodes", "Hook: exit code benar untuk %d kasus (blok=2, lolos=0, input rusak=blok)" % len(cases), not bad, bad, True)

    nopy = os.path.join(TMP, "nopy-bin")
    os.makedirs(nopy, exist_ok=True)
    for tool in ("dirname", "cat"):
        src = shutil.which(tool)
        if src and not os.path.lexists(os.path.join(nopy, tool)):
            os.symlink(src, os.path.join(nopy, tool))
    bash = shutil.which("bash")
    rc1, _, e1 = sh([bash, wrap, "bash"], inp='{"tool_input":{"command":"ls"}}', env={"PATH": nopy, "CLAUDE_PROJECT_DIR": P})
    rc2, _, _ = sh([bash, wrap, "files"], inp='{"tool_name":"Read","tool_input":{"file_path":"a"}}', env={"PATH": nopy})
    rc3, _, _ = sh([bash, wrap, "session"], inp="{}", env={"PATH": nopy})
    check("L1.failclosed.nopython", "Hook fail closed: tanpa python3, Bash dan file tool diblok, session tidak", (rc1, rc2, rc3) == (2, 2, 0) and "fail closed" in e1,
          "rc=%s,%s,%s err=%s" % (rc1, rc2, rc3, e1[:120]), True)
    lone = os.path.join(TMP, "lone-hooks")
    os.makedirs(lone, exist_ok=True)
    shutil.copy(wrap, lone)
    rc, _, _ = hook("bash", '{"tool_input":{"command":"ls"}}', w=os.path.join(lone, "guard.sh"))
    check("L1.failclosed.noguard", "Hook fail closed: ees_guard.py hilang, perintah diblok", rc == 2, "rc=%s" % rc, True)

    t0 = time.time()
    for _ in range(10):
        hook("bash", '{"tool_input":{"command":"npm test"}}')
    per = (time.time() - t0) / 10
    check("L1.perf", "Hook cepat (rata-rata %.0f ms per panggilan, batas 800 ms)" % (per * 1000), per < 0.8, "%.3fs" % per)
    big = "echo " + ("x" * 200000)
    rc, _, _ = hook("bash", json.dumps({"tool_input": {"command": big}}))
    rc2, _, _ = hook("bash", json.dumps({"tool_input": {"command": "echo 'héllo wörld ✓' && ls"}}))
    check("L1.robust", "Hook tahan perintah 200 KB dan teks unicode", rc == 0 and rc2 == 0, "rc=%s,%s" % (rc, rc2))

    home = new_home("l1")
    e = env_for(home, stubs("l1"))
    rc, out, err = sh(EES + ["new", os.path.join(home, "sess")], env=e)
    proj = os.path.join(home, "sess")
    pe = dict(e, CLAUDE_PROJECT_DIR=proj)
    w2 = os.path.join(proj, ".claude", "hooks", "guard.sh")
    os.makedirs(os.path.join(proj, "docs", "handoffs"), exist_ok=True)
    open(os.path.join(proj, "docs", "STATE.md"), "w").write("# STATE\n\n## Now\n- Active task: demo / T-01 MARKER_STATE_NOW\n\n## Locked versions\nx\n")
    open(os.path.join(proj, "docs", "handoffs", "2026-12-01-demo.md"), "w").write("x")
    rc, out, _ = sh(["bash", w2, "session"], inp='{"source":"compact"}', env=pe, cwd=proj)
    ok = rc == 0 and all(s in out for s in ("EES Fable MAX", "Guardrails: OK", "MARKER_STATE_NOW", "2026-12-01-demo.md", "compacted")) and "Locked versions" not in out
    check("L1.session.memory", "SessionStart: status guardrail, isi STATE.md (Now), handoff terakhir dan pengingat compaction masuk konteks", ok, out[:400])
    sp = os.path.join(proj, ".claude", "settings.json")
    orig = open(sp).read()
    s = json.loads(orig)
    s["sandbox"]["enabled"] = False
    s["permissions"]["disableBypassPermissionsMode"] = "allow"
    open(sp, "w").write(json.dumps(s))
    rc, out, _ = sh(["bash", w2, "session"], inp="{}", env=pe, cwd=proj)
    check("L1.session.tamper", "SessionStart: setting yang dilemahkan memunculkan GUARDRAIL WARNING", rc == 0 and "GUARDRAIL WARNING" in out and "sandbox.enabled" in out, out[:300], True)
    open(os.path.join(proj, ".claude", "settings.local.json"), "w").write('{"sandbox":{"allowUnsandboxedCommands":true}}')
    open(sp, "w").write(orig)
    ok2, bad2 = load_guard(os.path.join(proj, ".claude", "hooks", "ees_guard.py"))._guard_status(proj)
    check("L1.status.local", "Status guardrail mendeteksi settings.local.json yang membuka sandbox", (not ok2) and any("unsandboxed" in b for b in bad2), bad2, True)
    os.remove(os.path.join(proj, ".claude", "settings.local.json"))
