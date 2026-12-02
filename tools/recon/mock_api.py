#!/usr/bin/env python3
"""Mock Anthropic Messages API (stdlib only) for harness tests: real CLI, scripted model, no cost."""
import argparse, json, os, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=8787)
ap.add_argument("--log", required=True)
ap.add_argument("--scenario")
A = ap.parse_args()
os.makedirs(A.log, exist_ok=True)
STEPS = json.load(open(A.scenario)) if A.scenario else [{"text": "MOCK_DONE"}]
LOCK = threading.Lock()
COUNT = {"n": 0}


def count_tool_results(messages):
    n = 0
    for m in messages or []:
        c = m.get("content")
        if isinstance(c, list):
            n += sum(1 for b in c if isinstance(b, dict) and b.get("type") == "tool_result")
    return n


def build_message(body):
    tools = [t.get("name") for t in (body.get("tools") or [])]
    if "Bash" in tools:
        i = count_tool_results(body.get("messages"))
        step = STEPS[i] if i < len(STEPS) else {"text": "MOCK_SCENARIO_EXHAUSTED"}
    else:
        step = {"text": "ok"}
    now = time.time()
    if "tool" in step:
        content = [{"type": "tool_use", "id": "toolu_mock_%d" % int(now * 1000000), "name": step["tool"], "input": step["input"]}]
        stop = "tool_use"
    else:
        content = [{"type": "text", "text": step["text"]}]
        stop = "end_turn"
    return {"id": "msg_mock_%d" % int(now * 1000), "type": "message", "role": "assistant", "model": body.get("model", "mock"),
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 100, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}


def sse_events(msg):
    start = dict(msg)
    start["content"] = []
    start["stop_reason"] = None
    start["usage"] = dict(msg["usage"], output_tokens=1)
    yield "message_start", {"type": "message_start", "message": start}
    for idx, block in enumerate(msg["content"]):
        if block["type"] == "text":
            yield "content_block_start", {"type": "content_block_start", "index": idx, "content_block": {"type": "text", "text": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": idx, "delta": {"type": "text_delta", "text": block["text"]}}
        else:
            yield "content_block_start", {"type": "content_block_start", "index": idx,
                                          "content_block": {"type": "tool_use", "id": block["id"], "name": block["name"], "input": {}}}
            yield "content_block_delta", {"type": "content_block_delta", "index": idx,
                                          "delta": {"type": "input_json_delta", "partial_json": json.dumps(block["input"])}}
        yield "content_block_stop", {"type": "content_block_stop", "index": idx}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None},
                            "usage": {"output_tokens": msg["usage"]["output_tokens"]}}
    yield "message_stop", {"type": "message_stop"}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def _record(self, body, summary):
        with LOCK:
            COUNT["n"] += 1
            n = COUNT["n"]
        keep = ("anthropic-beta", "anthropic-version", "user-agent", "x-app", "content-type", "authorization", "x-api-key")
        hdr = {k.lower(): v for k, v in self.headers.items() if k.lower() in keep}
        for k in ("authorization", "x-api-key"):
            if k in hdr:
                hdr[k] = hdr[k][:10] + "..."
        with open(os.path.join(A.log, "req_%03d.json" % n), "w") as f:
            json.dump({"n": n, "method": self.command, "path": self.path, "headers": hdr, "body": body, "response_summary": summary}, f)

    def _json(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/health"):
            return self._json(200, {"ok": True})
        self._record(None, "generic-200")
        self._json(200, {})

    do_HEAD = do_GET

    def do_POST(self):
        ln = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(ln) if ln else b""
        try:
            body = json.loads(raw.decode() or "{}")
        except Exception:
            body = {"_raw": raw[:2000].decode("latin1")}
        path = self.path.split("?")[0]
        if path.endswith("/count_tokens"):
            self._record(body, "count_tokens")
            return self._json(200, {"input_tokens": 1234})
        if path.endswith("/messages"):
            msg = build_message(body if isinstance(body, dict) else {})
            self._record(body, {"stop": msg["stop_reason"], "content": msg["content"]})
            if isinstance(body, dict) and body.get("stream"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                for name, data in sse_events(msg):
                    self.wfile.write(("event: %s\ndata: %s\n\n" % (name, json.dumps(data))).encode())
                    self.wfile.flush()
                return
            return self._json(200, msg)
        self._record(body, "generic-200")
        self._json(200, {})


ThreadingHTTPServer(("127.0.0.1", A.port), H).serve_forever()
