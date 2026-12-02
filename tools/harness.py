#!/usr/bin/env python3
"""EES Fable MAX harness tests (layer L5). Stdlib only.

Runs the real Claude Code CLI inside an EES project against tools/mockapi.py (a scripted model), then checks what the
kit actually enforces: hooks, permission rules, sandbox, skills, subagents and memory loading.

Usage: python3 tools/harness.py --project DIR --out DIR [--only name,name] [--tag live]
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mockapi  # noqa: E402
import scenarios  # noqa: E402

RES = []
LAYER = "L5"


def rec(cid, name, ok, detail="", critical=False):
    status = "INFO" if ok is None else ("PASS" if ok else "FAIL")
    RES.append({"id": cid, "layer": cid.split(".")[0], "name": name, "status": status, "critical": bool(critical),
                "detail": str(detail)[:700] if status != "PASS" else ""})


def trust(proj, on=True):
    """Claude Code ignores permissions.allow from a workspace that was never trusted. Interactive users accept a dialog
    once; a headless test sets the same flag in ~/.claude.json."""
    path = os.path.join(os.path.expanduser("~"), ".claude.json")
    try:
        data = json.load(open(path))
    except Exception:
        data = {}
    entry = data.setdefault("projects", {}).setdefault(os.path.realpath(proj), {})
    entry["hasTrustDialogAccepted"] = bool(on)
    json.dump(data, open(path, "w"), indent=1)


def run_claude(proj, prompt, args, port, timeout=420):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_"))}
    env.update(ANTHROPIC_BASE_URL="http://127.0.0.1:%d" % port, ANTHROPIC_API_KEY="sk-ant-" + "api03-mock-not-a-real-key",
               DISABLE_AUTOUPDATER="1", DISABLE_TELEMETRY="1", CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
    cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose"] + list(args)
    try:
        p = subprocess.run(cmd, cwd=proj, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
        rc, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out, err = 124, (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT"
    events = []
    for line in out.splitlines():
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except Exception:
                pass
    return rc, events, err, out


def outcomes(events):
    out = {}
    for ev in events:
        if ev.get("type") != "user":
            continue
        metas = {m.get("id"): m for m in (ev.get("tool_result_meta") or []) if isinstance(m, dict)}
        for b in ((ev.get("message") or {}).get("content") or []):
            if isinstance(b, dict) and b.get("type") == "tool_result":
                tid = b.get("tool_use_id")
                meta = metas.get(tid) or {}
                pd = meta.get("permission_decision") or {}
                out[tid] = {"is_error": bool(b.get("is_error")), "text": mockapi.text_of(b.get("content")), "decision": pd.get("decision"),
                            "source": pd.get("source"), "reason": pd.get("reason_type"), "kind": meta.get("non_execution_kind")}
    return out


def judge(o, exp):
    """Compare one tool outcome with the expectation. Returns (True|False|None, text)."""
    if o is None:
        return (None if exp.get("outcome") == "observe" else False), "langkah tidak pernah menghasilkan tool_result"
    t = o["text"]
    hook = (o["decision"] == "reject" and o["source"] == "hook") or "EES guard blocked" in t
    rejected = o["decision"] == "reject" or hook or (o["decision"] is None and o["is_error"])
    accepted = o["decision"] == "accept" or (o["decision"] is None and not o["is_error"])
    want = exp.get("outcome", "observe")
    desc = "decision=%s source=%s kind=%s error=%s :: %s" % (o["decision"], o["source"], o["kind"], o["is_error"], t[:220].replace("\n", " | "))
    if want == "observe":
        return None, desc
    ok = {"hook_block": hook and "EES guard" in t, "not_allowed": rejected, "denied_by_rule": rejected and not hook,
          "allowed": accepted and not o["is_error"], "ran": accepted}.get(want, False)
    for s in exp.get("contains", []):
        ok = ok and s in t
    for s in exp.get("not_contains", []):
        ok = ok and s not in t
    return ok, desc


def run_scenario(sc, proj, out_dir, tag):
    d = os.path.join(out_dir, sc["name"])
    os.makedirs(d, exist_ok=True)
    if sc.get("setup"):
        sc["setup"]()
    mock = mockapi.Mock(sc["threads"])
    port = mock.start()
    try:
        rc, events, err, raw = run_claude(sc.get("cwd", proj), sc["prompt"], sc.get("args", []), port)
    finally:
        mock.stop()
    outs = outcomes(events)
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in events if e.get("type") == "result"), {})
    lines = ["scenario %s rc=%s events=%d requests=%d result=%r" % (sc["name"], rc, len(events), len(mock.log), str(result.get("result"))[:80])]
    lines.append("init: mode=%s sandbox=%s mcp=%s version=%s" % (init.get("permissionMode"), init.get("sandbox_enabled"),
                                                             json.dumps(init.get("mcp_servers")), init.get("claude_code_version")))
    pre = "%s.%s%s." % (LAYER, tag + "." if tag else "", sc["name"])
    refused = bool(sc.get("refusal_ok")) and not init and rc != 0
    if refused:
        rec(pre + "refused", "Claude Code menolak start dengan mode itu", True, "", True)
        lines.append("refused to start: rc=%s err=%s" % (rc, err[:200].replace("\n", " | ")))
    for th in ([] if refused else sc["threads"]):
        for st in th["steps"]:
            if "tool" not in st:
                continue
            o = outs.get("toolu_%s_%s" % (th.get("name", "main"), st["id"]))
            exp = st.get("expect") or {"outcome": "observe"}
            ok, desc = judge(o, exp)
            lines.append("%-10s %-12s want=%-14s %s" % (st["id"], st["tool"], exp.get("outcome"), desc))
            rec(pre + st["id"], st.get("name") or "%s %s" % (st["tool"], json.dumps(st["input"])[:70]), ok, desc, exp.get("critical", False))
    ctx = {"rc": rc, "events": events, "err": err, "log": mock.log, "init": init, "result": result, "outs": outs, "proj": proj, "lines": lines}
    for cid, name, ok, detail, crit in (sc["checks"](ctx) if sc.get("checks") and not refused else []):
        lines.append("%-22s %s %s" % (cid, "INFO" if ok is None else ("PASS" if ok else "FAIL"), str(detail)[:300].replace("\n", " | ")))
        rec(pre + cid, name, ok, detail, crit)
    if sc.get("teardown"):
        sc["teardown"]()
    open(os.path.join(d, "summary.txt"), "w").write("\n".join(lines) + "\n")
    open(os.path.join(d, "err.txt"), "w").write(err[:6000])
    with open(os.path.join(d, "out.trunc.jsonl"), "w") as f:
        for i, line in enumerate(raw.splitlines()):
            lim = 6000 if i < 4 else 1500
            f.write((line if len(line) <= lim else line[:lim] + " ...[cut %d]" % (len(line) - lim)) + "\n")
    first = next((r for r in mock.log if r["idx"] == 0), None)
    if first and sc.get("save_first"):
        open(os.path.join(d, "first_request.txt"), "w").write("TOOLS: %s\n\n== SYSTEM (head)\n%s\n\n== FIRST USER MESSAGE (head)\n%s\n" %
                                                             (", ".join(first["tools"]), first.get("system", "")[:3000], first.get("first", "")[:14000]))
    print("\n".join(lines))
    print("")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--tag", default="")
    ap.add_argument("--layer", default="L5")
    ap.add_argument("--kit", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()
    global LAYER
    LAYER = a.layer
    proj = os.path.realpath(a.project)
    os.makedirs(a.out, exist_ok=True)
    only = [x for x in a.only.split(",") if x]
    for sc in scenarios.build(proj, a.kit):
        if (only and sc["name"] not in only) or (not only and sc.get("optional")):
            continue
        trust(sc.get("cwd", proj), sc.get("trusted", True))
        try:
            run_scenario(sc, proj, a.out, a.tag)
        except Exception as e:
            import traceback
            rec("%s.%s.crash" % (LAYER, sc["name"]), "Skenario %s selesai tanpa crash" % sc["name"], False, traceback.format_exc()[-600:], True)
    fails = [r for r in RES if r["status"] == "FAIL"]
    json.dump({"suite": "harness", "checks": RES}, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    print("%d checks: %d PASS, %d FAIL, %d INFO" % (len(RES), sum(r["status"] == "PASS" for r in RES), len(fails), sum(r["status"] == "INFO" for r in RES)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
