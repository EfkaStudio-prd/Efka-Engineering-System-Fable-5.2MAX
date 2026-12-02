#!/usr/bin/env python3
"""Minimal MCP stdio probe (stdlib only): initialize, tools/list and optionally one tools/call. Prints one JSON summary.

Usage: python3 tools/mcp_probe.py [--call TOOL JSON_ARGS] -- <server command...>
Exit code 0 when the server answered (and the optional call returned without an error).
"""
import json
import os
import queue
import subprocess
import sys
import threading
import time

argv = sys.argv[1:]
call = None
if argv[:1] == ["--call"]:
    call = (argv[1], json.loads(argv[2]))
    argv = argv[3:]
if argv[:1] == ["--"]:
    argv = argv[1:]
timeout = float(os.environ.get("PROBE_TIMEOUT", "180"))
t0 = time.time()
res = {"cmd": argv, "ok": False}
try:
    p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
except Exception as e:
    res["error"] = "spawn: %s" % e
    print(json.dumps(res))
    sys.exit(1)
q, err = queue.Queue(), []


def rd():
    for line in p.stdout:
        q.put(line)
    q.put(None)


def rderr():
    for line in p.stderr:
        err.append(line)


threading.Thread(target=rd, daemon=True).start()
threading.Thread(target=rderr, daemon=True).start()


def send(o):
    p.stdin.write(json.dumps(o) + "\n")
    p.stdin.flush()


def wait(id_, deadline):
    while time.time() < deadline:
        try:
            line = q.get(timeout=min(1.0, max(0.05, deadline - time.time())))
        except queue.Empty:
            continue
        if line is None:
            return None
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("id") == id_:
            return o
    return None


try:
    deadline = t0 + timeout
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "ees-mcp-probe", "version": "1"}}})
    r = wait(1, deadline)
    if not r or "result" not in r:
        res["error"] = "no initialize result"
    else:
        res["protocolVersion"] = r["result"].get("protocolVersion")
        res["serverInfo"] = r["result"].get("serverInfo")
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        r2 = wait(2, deadline)
        if r2 and "result" in r2:
            tools = [t.get("name") for t in r2["result"].get("tools", [])]
            res["tool_count"] = len(tools)
            res["tools"] = tools[:40]
            res["ok"] = True
            if call:
                send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": call[0], "arguments": call[1]}})
                r3 = wait(3, deadline)
                if r3 and "result" in r3:
                    text = "\n".join(c.get("text", "") for c in r3["result"].get("content", []) if isinstance(c, dict))
                    res["call_is_error"] = bool(r3["result"].get("isError"))
                    res["call_text"] = text[:2500]
                    res["ok"] = not res["call_is_error"]
                else:
                    res["ok"] = False
                    res["error"] = "no tools/call result: %s" % json.dumps(r3)[:300]
        else:
            res["error"] = "no tools/list result"
except Exception as e:
    res["error"] = "%s: %s" % (type(e).__name__, e)
finally:
    res["seconds"] = round(time.time() - t0, 1)
    try:
        p.terminate()
        p.wait(timeout=5)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass
    res["stderr_tail"] = "".join(err)[-600:]
print(json.dumps(res, indent=1))
sys.exit(0 if res["ok"] else 1)
