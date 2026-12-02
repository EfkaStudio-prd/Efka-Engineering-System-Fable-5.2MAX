#!/usr/bin/env python3
"""Mock Anthropic Messages API (stdlib only). The real Claude Code CLI talks to this instead of a model,
so harness tests are deterministic and cost nothing. A scenario is a list of threads; each thread is picked by a
marker in the first user message (or the system prompt) and replays its scripted steps in order."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def text_of(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        content = [content]
    out = []
    for b in content:
        if isinstance(b, str):
            out.append(b)
        elif isinstance(b, dict):
            if b.get("type") == "text":
                out.append(b.get("text", ""))
            elif b.get("type") == "tool_result":
                out.append(text_of(b.get("content")))
            elif "text" in b:
                out.append(str(b["text"]))
    return "\n".join(out)


def sse(msg):
    start = dict(msg, content=[], stop_reason=None, usage=dict(msg["usage"], output_tokens=1))
    yield "message_start", {"type": "message_start", "message": start}
    for i, b in enumerate(msg["content"]):
        if b["type"] == "text":
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}}
        else:
            yield "content_block_start", {"type": "content_block_start", "index": i,
                                          "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i,
                                          "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}}
        yield "content_block_stop", {"type": "content_block_stop", "index": i}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None},
                            "usage": {"output_tokens": msg["usage"]["output_tokens"]}}
    yield "message_stop", {"type": "message_stop"}


class Mock:
    def __init__(self, threads):
        self.threads = threads
        self.log = []
        self.lock = threading.Lock()
        self.srv = None
        self.port = 0

    def pick(self, sys_text, first_text):
        for i, th in enumerate(self.threads):
            if th["match"] in first_text or th["match"] in sys_text:
                return i
        return None

    def reply(self, body):
        msgs = body.get("messages") or []
        tools = [t.get("name") for t in (body.get("tools") or [])]
        sys_text = text_of(body.get("system"))
        head = []
        for m in msgs:
            if m.get("role") == "assistant":
                break
            head.append(text_of(m.get("content")))
        first_text = "\n".join(head)
        ti = self.pick(sys_text, first_text)
        idx = sum(1 for m in msgs if m.get("role") == "assistant")
        delta = []
        for m in reversed(msgs):
            if m.get("role") == "assistant":
                break
            delta.insert(0, text_of(m.get("content")))
        if ti is None:
            step = {"text": "ok"} if not tools else {"text": "MOCK_NO_THREAD"}
            name = "-"
        else:
            steps = self.threads[ti]["steps"]
            step = steps[idx] if idx < len(steps) else {"text": "MOCK_SCENARIO_EXHAUSTED"}
            name = self.threads[ti].get("name", str(ti))
        rec = {"thread": name, "idx": idx, "tools": tools, "model": body.get("model"), "stream": bool(body.get("stream")),
               "delta": "\n".join(delta)[:30000], "step": step.get("id", "")}
        if idx == 0:
            rec["system"] = sys_text
            rec["first"] = first_text
        with self.lock:
            rec["n"] = len(self.log) + 1
            self.log.append(rec)
        if "tool" in step:
            content = [{"type": "tool_use", "id": "toolu_%s_%s" % (name, step["id"]), "name": step["tool"], "input": step["input"]}]
            stop = "tool_use"
        else:
            content = [{"type": "text", "text": step["text"]}]
            stop = "end_turn"
        return {"id": "msg_mock_%d" % rec["n"], "type": "message", "role": "assistant", "model": body.get("model", "mock"), "content": content,
                "stop_reason": stop, "stop_sequence": None,
                "usage": {"input_tokens": 100, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}

    def start(self):
        mock = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.0"

            def log_message(self, *a):
                pass

            def _json(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self._json(200, {"ok": True})

            do_HEAD = do_GET

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                try:
                    body = json.loads(raw.decode() or "{}")
                except Exception:
                    body = {}
                path = self.path.split("?")[0]
                if path.endswith("/count_tokens"):
                    return self._json(200, {"input_tokens": 1234})
                if not path.endswith("/messages") or not isinstance(body, dict):
                    return self._json(200, {})
                msg = mock.reply(body)
                if body.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    for name, data in sse(msg):
                        self.wfile.write(("event: %s\ndata: %s\n\n" % (name, json.dumps(data))).encode())
                        self.wfile.flush()
                    return
                self._json(200, msg)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self.port

    def stop(self):
        if self.srv:
            self.srv.shutdown()
            self.srv.server_close()
