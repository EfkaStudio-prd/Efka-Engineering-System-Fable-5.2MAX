#!/usr/bin/env python3
"""Compact digest of mock API request logs, small enough to read as CI evidence."""
import glob, json, os, sys

d = sys.argv[1]


def trunc(s, n=1500, tail=0):
    s = s if isinstance(s, str) else json.dumps(s)
    if len(s) <= n + tail:
        return s
    return s[:n] + "\n...[%d chars cut]...\n" % (len(s) - n - tail) + (s[-tail:] if tail else "")


def blocks(content):
    if isinstance(content, str):
        return [("text", content)]
    out = []
    for b in content or []:
        t = b.get("type")
        if t == "text":
            out.append(("text", b.get("text", "")))
        elif t == "tool_result":
            c = b.get("content")
            if isinstance(c, list):
                c = "\n".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
            out.append(("tool_result is_error=%s" % b.get("is_error"), c if isinstance(c, str) else json.dumps(c)))
        elif t == "tool_use":
            out.append(("tool_use", json.dumps({"name": b.get("name"), "input": b.get("input")})))
        else:
            out.append((str(t), json.dumps(b)[:500]))
    return out


files = sorted(glob.glob(os.path.join(d, "req_*.json")))
print("# digest: %d requests\n" % len(files))
main_seen = 0
for f in files:
    r = json.load(open(f))
    body = r.get("body") or {}
    if not isinstance(body, dict):
        body = {"_": body}
    tools = body.get("tools") or []
    names = [t.get("name") for t in tools]
    is_main = "Bash" in names
    print("## %s %s %s main=%s stream=%s model=%s max_tokens=%s tools=%d msgs=%d" % (
        os.path.basename(f), r.get("method"), r.get("path"), is_main, body.get("stream"), body.get("model"),
        body.get("max_tokens"), len(tools), len(body.get("messages") or [])))
    print("headers:", json.dumps(r.get("headers")))
    if "messages" not in body:
        print("body:", trunc(json.dumps(body), 600), "\n")
        continue
    sysb = body.get("system")
    sys_text = sysb if isinstance(sysb, str) else "\n---\n".join(b.get("text", "") for b in (sysb or []) if isinstance(b, dict))
    if is_main:
        main_seen += 1
        if main_seen == 1:
            print("\n### tool names\n" + ", ".join(map(str, names)))
            print("\n### selected tool schemas")
            for t in tools:
                n = t.get("name", "")
                if n in ("Bash", "Read", "Write", "Edit") or any(k in n.lower() for k in ("skill", "agent", "task")):
                    print("- %s: schema=%s" % (n, json.dumps(t.get("input_schema"))[:1500]))
                    print("  desc: %s" % trunc(t.get("description", ""), 600, 900))
            print("\n### system (%d chars)\n%s" % (len(sys_text), trunc(sys_text, 3000, 2500)))
            print("\n### other top-level: " + json.dumps({k: body[k] for k in body if k not in ("messages", "system", "tools")})[:1200])
            for i, m in enumerate(body["messages"]):
                for kind, txt in blocks(m.get("content")):
                    print("\n### msg[%d] %s %s (%d chars)\n%s" % (i, m.get("role"), kind, len(txt), trunc(txt, 6000, 1500)))
        else:
            m = body["messages"][-1]
            for kind, txt in blocks(m.get("content")):
                print("\n### last msg %s %s (%d chars)\n%s" % (m.get("role"), kind, len(txt), trunc(txt, 2500, 500)))
    else:
        print("system:", trunc(sys_text, 700))
        for m in body["messages"][-2:]:
            for kind, txt in blocks(m.get("content")):
                print("- %s %s: %s" % (m.get("role"), kind, trunc(txt, 700)))
    print("\nresponse: " + trunc(json.dumps(r.get("response_summary")), 400) + "\n")
