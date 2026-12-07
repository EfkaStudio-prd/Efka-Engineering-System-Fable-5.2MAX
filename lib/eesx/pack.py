"""Deterministic, bounded outlines for source files and folders."""
import csv
import hashlib
import json
import os
import re
import ast

CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".c", ".h", ".cpp",
            ".hpp", ".java", ".cs", ".sh", ".rb", ".php", ".kt", ".swift", ".lua"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "dist", "build"}
SIGNAL = re.compile(r"error|fail|fatal|panic|exception|traceback|denied|timeout|refused|segfault|assert|killed|out of memory", re.I)
TS = re.compile(r"^(?:\[?\d{4}[-/]\d\d[-/]\d\d|\d\d:\d\d(?::\d\d)?|\d{4}-\d\d-\d\d[T ])")
LEVEL = re.compile(r"^(?:\[[A-Z]+\]|(?:DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL|TRACE|NOTICE)\b)", re.I)


def _kind(path, data, is_dir=False):
    if is_dir: return "folder"
    if b"\0" in data[:8192]: return "binary"
    ext = os.path.splitext(path)[1].lower()
    if ext in (".log", ".out"): return "log"
    lines = data.decode("utf-8", "replace").splitlines()
    sample = lines[:400]
    if sample and sum(bool(TS.match(x) or LEVEL.match(x)) for x in sample) / len(sample) >= .3: return "log"
    if ext in CODE_EXT: return "code"
    if ext == ".json": return "json"
    if ext in (".csv", ".tsv"): return "csv"
    if ext in (".md", ".rst", ".txt") and _headings(lines): return "markdown"
    return "text"


def _headings(lines):
    return any(re.match(r"^\s{0,3}(?:#{1,6}\s+|=+\s*$|-+\s*$)", x) for x in lines)


def _read_file(path):
    h = hashlib.sha256(); total = 0; lines = 0; sample = bytearray(); too = False; last = b""
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk: break
            h.update(chunk); total += len(chunk); lines += chunk.count(b"\n"); last = chunk[-1:]

            if len(sample) < 64 * 1024 * 1024:
                sample.extend(chunk[:64 * 1024 * 1024 - len(sample)])
            else: too = True
    if total and last != b"\n": lines += 1
    return bytes(sample), total, lines, h.hexdigest(), too


def _short(v, n=40):
    if isinstance(v, str): return v.replace("\n", " ")[:n]
    return str(v)[:n]


def _line_text(lines, limit=110):
    return " ".join(x.strip() for x in lines).strip()[:limit]


def _code_outline(text, lines):
    out = []; imports = []; markers = []
    for i, line in enumerate(lines, 1):
        if re.match(r"^\s*(?:import|from)\s+", line):
            m = re.match(r"^\s*(?:from\s+([^\s]+)|import\s+([^\s,]+))", line)
            if m: imports.append(m.group(1) or m.group(2))
        if re.search(r"TODO|FIXME|XXX", line, re.I) and len(markers) < 5: markers.append(i)
    try:
        tree = ast.parse(text)
        def walk(nodes, level=0):
            for node in nodes:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    sig = lines[node.lineno - 1].strip() if node.lineno <= len(lines) else node.__class__.__name__
                    out.append("  " * level + "L%d: %s" % (node.lineno, sig[:110]))
                    walk(getattr(node, "body", []), level + 1)
                elif isinstance(node, ast.Assign):
                    names = [x.id for x in node.targets if isinstance(x, ast.Name) and x.id.isupper()]
                    if names: out.append("  " * level + "L%d: %s" % (node.lineno, _line_text(lines[node.lineno - 1:node.lineno])))
                elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id.isupper():
                    out.append("  " * level + "L%d: %s" % (node.lineno, _line_text(lines[node.lineno - 1:node.lineno])))
        walk(tree.body)
    except (SyntaxError, ValueError):
        for i, line in enumerate(lines, 1):
            if re.match(r"^\s*(?:class|def|function|export\s+(?:const|function)|fn|func)\b", line):
                out.append("L%d: %s" % (i, line.strip()[:110]))
    if imports:
        vals = sorted(set(imports))
        out.insert(0, "imports: %d (%s)" % (len(imports), ", ".join(vals[:10])))
    if markers: out.append("markers TODO/FIXME/XXX: %d (lines %s)" % (len(markers), ", ".join(map(str, markers))))
    elif any(re.search(r"TODO|FIXME|XXX", x, re.I) for x in lines): out.append("markers TODO/FIXME/XXX: present")
    return out


def _markdown(lines, head, tail):
    positions = [(i, x.strip()) for i, x in enumerate(lines, 1) if re.match(r"^\s*#{1,6}\s+", x)]
    if not positions:
        return lines[:head] + (["..."] if len(lines) > head + tail else []) + (lines[-tail:] if len(lines) > head else [])
    out = []
    for j, (line, title) in enumerate(positions):
        end = positions[j + 1][0] - 1 if j + 1 < len(positions) else len(lines)
        out.append("L%d: %s (%d lines)" % (line, title, max(0, end - line + 1)))
    return out


def _json_outline(value, depth=0, path=""):
    if depth > 3: return ["  " * depth + path + ": ..."]
    if isinstance(value, dict):
        out = []
        for key in sorted(value):
            val = value[key]; name = (path + "." if path else "") + str(key)
            if isinstance(val, (dict, list)):
                out.append("  " * depth + name + ": " + type(val).__name__)
                out += _json_outline(val, depth + 1, name)
            else: out.append("  " * depth + name + ": %s = %s" % (type(val).__name__, _short(val)))
        return out
    if isinstance(value, list):
        out = ["  " * depth + (path or "value") + ": array[%d]" % len(value)]
        for i, val in enumerate(value[:20]): out += _json_outline(val, depth + 1, "%s[%d]" % (path or "value", i))
        return out
    return ["  " * depth + (path or "value") + ": %s = %s" %
            (type(value).__name__, _short(value))]


def _csv_outline(lines, path):
    delim = "\t" if path.lower().endswith(".tsv") else ","
    rows = list(csv.reader(lines, delimiter=delim));
    if not rows: return ["delimiter %r; columns 0; rows 0" % delim]
    names = rows[0]; body = rows[1:]; out = ["delimiter %r; columns: %s; rows: %d" % (delim, ", ".join(names), len(body))]
    for j, name in enumerate(names):
        vals = [r[j] for r in body if j < len(r) and r[j] != ""]
        integer = all(re.match(r"^[+-]?\d+$", v) for v in vals)
        numeric = all(_is_float(v) for v in vals)
        typ = "empty" if not vals else "int" if integer else "float" if numeric else "text"
        extra = ""
        if typ in ("int", "float"): extra = ", min %s, max %s" % (min(map(float, vals)), max(map(float, vals)))
        out.append("%s: %s%s" % (name, typ, extra))
    out.append("first rows: " + repr(body[:3]))
    return out


def _is_float(v):
    try: float(v); return True
    except ValueError: return False


def _norm(line):
    x = re.sub(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}\b", "<UUID>", line)
    x = TS.sub("<TS>", x)
    x = re.sub(r"\b[0-9a-fA-F]{8,}\b", "<HEX>", x)
    x = re.sub(r"\b\d+(?:\.\d+)?\b", "<N>", x)
    return x.strip()


def _log_outline(lines):
    groups = {}
    for i, line in enumerate(lines, 1):
        key = _norm(line); g = groups.setdefault(key, [0, i, i, line.strip()[:120]])
        g[0] += 1; g[2] = i
    out = ["patterns:"]
    for key, g in sorted(groups.items(), key=lambda x: (-x[1][0], x[1][1]))[:15]:
        out.append("%d lines %d..%d: %s" % (g[0], g[1], g[2], g[3]))
    signals = {}
    for i, line in enumerate(lines, 1):
        if SIGNAL.search(line):
            key = _norm(line); g = signals.setdefault(key, [0, i, i]); g[0] += 1; g[2] = i
    out.append("signal:")
    for key, g in sorted(signals.items(), key=lambda x: x[1][1])[:25]: out.append("%d lines %d..%d: %s" % (g[0], g[1], g[2], key[:120]))
    stamps = [line.strip() for line in lines if TS.match(line)]
    if stamps: out.append("timestamps: first %s; last %s" % (stamps[0][:80], stamps[-1][:80]))
    return out


def _folder(path):
    files = []
    for root, dirs, names in os.walk(path):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for name in sorted(names):
            p = os.path.join(root, name)
            try: files.append((p, os.path.relpath(p, path), os.path.getsize(p)))
            except OSError: pass
    ext = {}
    for p, rel, size in files:
        e = os.path.splitext(rel)[1].lower() or "[no extension]"; ext[e] = [ext.get(e, [0, 0])[0] + 1, ext.get(e, [0, 0])[1] + size]
    out = ["files: %d" % len(files), "extensions:"]
    out += ["%s: %d files, %d bytes" % (e, ext[e][0], ext[e][1]) for e in sorted(ext, key=lambda x: (-ext[x][0], x))[:12]]
    out.append("largest:")
    out += ["%d bytes: %s" % (size, rel) for _, rel, size in sorted(files, key=lambda x: (-x[2], x[1]))[:15]]
    entries = [rel for _, rel, _ in files
              if os.path.basename(rel).upper().startswith(("README", "AGENTS.md", "CLAUDE.md"))
              or os.path.basename(rel) in ("package.json", "pyproject.toml", "Makefile", "Cargo.toml", "go.mod")
              or rel.endswith(".sln")]
    out.append("entry files: " + (", ".join(sorted(entries)) if entries else "none")); out.append("tree:")
    for _, rel, _ in files:
        if rel.count(os.sep) <= 1: out.append(rel)
    return out, files


def _hash_folder(path, files):
    h = hashlib.sha256()
    for p, rel, _ in sorted(files, key=lambda x: x[1]):
        h.update(rel.encode()); h.update(b"\0")
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()


def pack(path, opts=None):
    opts = opts or {}; budget = max(1, int(opts.get("budget", 6000))); head = int(opts.get("head", 15)); tail = int(opts.get("tail", 10))
    try:
        is_dir = os.path.isdir(path)
        if is_dir:
            body, files = _folder(path); total = sum(x[2] for x in files); digest = _hash_folder(path, files); line_count = 0; kind = "folder"
        else:
            data, total, line_count, digest, too = _read_file(path)
            text_data = data.decode("utf-8", "replace"); lines = text_data.splitlines(); kind = _kind(path, data)
            if kind == "binary": body = ["binary: %d bytes, sha256 %s; use ees binview" % (total, digest)]
            elif kind == "code": body = _code_outline(text_data, lines)
            elif kind == "markdown": body = _markdown(lines, head, tail)
            elif kind == "json":
                if too: kind = "text"; body = lines[:head] + lines[-tail:]
                else:
                    try: body = _json_outline(json.loads(text_data))
                    except (ValueError, TypeError):
                        kind = "text"
                        body = ["invalid JSON; text outline"] + lines[:head] + lines[-tail:]
            elif kind == "csv": body = _csv_outline(lines, path)
            elif kind == "log": body = _log_outline(lines)
            else: body = lines[:head] + (["..."] if len(lines) > head + tail else []) + (lines[-tail:] if len(lines) > head else [])
        grep = opts.get("grep")
        if grep is not None and kind not in ("binary", "folder"):
            try: rx = re.compile(grep)
            except re.error:
                first = "PACK %s | %s | %d bytes | %d lines | sha256 %s" % (path, kind, total, line_count, digest[:12])
                return {"ok": False, "path": path, "kind": kind, "bytes": total,
                        "lines": line_count, "sha256": digest, "text": first + "\ninvalid regular expression",
                        "items": 0, "truncated": False}
            src = text_data.splitlines(); matches = [i for i, line in enumerate(src, 1) if rx.search(line)]; selected = set()
            context = int(opts.get("context", 1))
            for i in matches[:int(opts.get("max_matches", 40))]: selected.update(range(max(1, i - context), min(len(src), i + context) + 1))
            body = ["grep matches: %d" % len(matches)] + ["L%d: %s" % (i, src[i - 1]) for i in sorted(selected)]
        first = "PACK %s | %s | %d bytes | %d lines | sha256 %s" % (path, kind, total, line_count, digest[:12])
        lines_out = [first] + body; truncated = False; original = len(lines_out); used = 0; kept = []
        for line in lines_out:
            need = len(line) + (1 if kept else 0)
            if used + need > budget and kept: truncated = True; break
            kept.append(line); used += need
        if truncated:
            remaining = original - len(kept)
            marker = "... truncated: %d more lines; raise --budget or use --grep" % remaining
            while kept and len("\n".join(kept + [marker])) > budget: kept.pop()
            kept.append(marker)
        return {"ok": True, "path": path, "kind": kind, "bytes": total,
                "lines": line_count, "sha256": digest, "text": "\n".join(kept),
                "items": len(body), "truncated": truncated}
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        return {"ok": False, "path": path, "kind": "unknown", "bytes": 0,
                "lines": 0, "sha256": "", "text": "PACK %s | unreadable: %s" % (path, exc),
                "items": 0, "truncated": False}
