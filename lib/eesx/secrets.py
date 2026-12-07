"""Credential-shaped string scanner using only the Python standard library."""
import fnmatch
import hashlib
import json
import math
import os
import re

from eesx.core import Report

_DEFAULT_EXCLUDE = [".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", "*.lock", "*.min.js"]
_PLACEHOLDER_RE = re.compile(r"^(?:changeme|change_me|example|sample|your_|xxx|<[^>]+>|\$\{[^}]+\})$", re.I)
_ENV_REF_RE = re.compile(r"(?:os\.environ|process\.env)", re.I)
_ASSIGN_KEYS = "(?:password|passwd|secret|token|api_key|apikey|api-key)"


def _entropy(value):
    if not value:
        return 0.0
    counts = {}
    for char in value:
        counts[char] = counts.get(char, 0) + 1
    n = float(len(value))
    return -sum((count / n) * math.log(count / n, 2) for count in counts.values())


def _placeholder(value):
    clean = value.strip().strip("'\"")
    return bool(_PLACEHOLDER_RE.match(clean)) or bool(_ENV_REF_RE.search(clean))


def _preview(value):
    value = value.strip()
    return "%s... (length %d)" % (value[:4], len(value))


def _read_baseline(path):
    if not path:
        return set()
    try:
        with open(path, "r", encoding="utf-8") as stream:
            data = json.load(stream)
        return set(str(x) for x in data if isinstance(x, str)) if isinstance(data, list) else set()
    except (OSError, ValueError, TypeError):
        return set()


def _excluded(rel, patterns):
    parts = rel.replace(os.sep, "/").split("/")
    for pattern in patterns:
        if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(rel.replace(os.sep, "/"), pattern):
            return True
        if any(fnmatch.fnmatch(part, pattern) for part in parts):
            return True
    return False


def _files(path, patterns):
    if os.path.isfile(path):
        root = os.path.dirname(os.path.abspath(path)) or os.getcwd()
        return root, [(os.path.basename(path), path)]
    root = os.path.abspath(path)
    found = []
    for current, dirs, names in os.walk(root):
        rel_current = os.path.relpath(current, root)
        if rel_current == ".":
            rel_current = ""
        dirs[:] = [d for d in dirs if not _excluded(os.path.join(rel_current, d), patterns)]
        for name in sorted(names):
            rel = os.path.join(rel_current, name) if rel_current else name
            if not _excluded(rel, patterns):
                found.append((rel, os.path.join(current, name)))
    return root, sorted(found)


def _fingerprint(rel, rule, matched):
    digest = hashlib.sha256(matched.encode("utf-8", "replace")).hexdigest()
    return hashlib.sha256((rel + ":" + rule + ":" + digest).encode("utf-8")).hexdigest()[:16]


def _detail(items):
    shown = []
    for item in items[:10]:
        shown.append("%s:%d %s %s" % (item["rel"], item["line"], item["rule"], _preview(item["match"])))
    if len(items) > 10:
        shown.append("%d more findings" % (len(items) - 10))
    return "; ".join(shown)


def _compile_patterns():
    # Build credential prefixes in pieces so this module does not contain credential-shaped text.
    aws = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")
    google = re.compile("\\b" + "A" + "Iza" + r"[A-Za-z0-9_-]{35}\b")
    github = re.compile(r"\b(?:" + "gh" + r"(?:p|o|u|s|r)_|" + "github" + "_pat_" + r")[A-Za-z0-9_]{20,100}\b")
    gitlab = re.compile("\\b" + "glpat" + r"-[A-Za-z0-9_-]{20,}\b")
    openai = re.compile("\\b" + "sk" + r"-(?:proj-)?[A-Za-z0-9_-]{16,}\b")
    anthropic = re.compile("\\b" + "sk" + "-ant-" + r"[A-Za-z0-9_-]{16,}\b")
    hugging = re.compile("\\b" + "hf" + "_" + r"[A-Za-z0-9]{20,}\b")
    groq = re.compile("\\b" + "gsk" + "_" + r"[A-Za-z0-9]{20,}\b")
    router = re.compile("\\b" + "sk" + "-or-v1-" + r"[A-Za-z0-9_-]{16,}\b")
    slack = re.compile("\\b" + "xox" + r"[abprs]-[A-Za-z0-9-]{10,}\b")
    telegram = re.compile(r"\b\d{8,10}:" + r"[A-Za-z0-9_-]{30,}\b")
    pem = re.compile(r"-{5}" + "BEGIN " + r"(?:RSA |EC |OPENSSH |DSA )?" + "PRIVATE " + "KEY" + r"-{5}")
    jwt = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
    url = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:([^\s/@]+)@[^\s]+", re.I)
    assignment = re.compile(r"\b" + _ASSIGN_KEYS + r"\b\s*[:=]\s*([\"'])([^\"']{8,})\1", re.I)
    hex_run = re.compile(r"\b[0-9a-fA-F]{40,}\b")
    base64_run = re.compile(r"\b[A-Za-z0-9+/=_-]{40,}\b")
    return {"private_keys": [pem], "cloud_keys": [aws, google], "vcs_tokens": [github, gitlab],
            "ai_keys": [openai, anthropic, hugging, groq, router], "chat_tokens": [slack, telegram],
            "urls_with_creds": [url], "jwt": [jwt], "assignments": [assignment],
            "hex": [hex_run], "base64": [base64_run]}


def _finding(rel, line, rule, value, allow, baseline):
    if any(rx.search(value) for rx in allow):
        return None
    if _fingerprint(rel, rule, value) in baseline:
        return None
    return {"rel": rel, "line": line, "rule": rule, "match": value}


def check_secrets(path, opts=None):
    opts = dict(opts or {})
    rep = Report("secrets", path)
    max_bytes = int(opts.get("max_bytes", 1048576))
    patterns = list(_DEFAULT_EXCLUDE) + list(opts.get("exclude", []) or [])
    baseline = _read_baseline(opts.get("baseline"))
    allow = []
    for expression in opts.get("allow", []) or []:
        try:
            allow.append(re.compile(expression))
        except (re.error, TypeError):
            continue
    if not os.path.exists(path):
        rep.fail("parse", "Path cannot be read: %s" % path)
        missing_ids = ("private_keys", "cloud_keys", "vcs_tokens", "ai_keys", "chat_tokens",
                       "urls_with_creds", "jwt", "assignments", "env_files", "high_entropy")
        for cid in missing_ids:
            rep.info(cid, "NOT_RUN: path cannot be read")
        rep.fact("files_scanned", 0)
        rep.fact("files_skipped", 0)
        rep.fact("bytes_scanned", 0)
        rep.fact("findings", 0)
        return rep
    rep.ok("parse", "Path can be read", True)
    root, candidates = _files(path, patterns)
    regexes = _compile_patterns()
    categories = ("private_keys", "cloud_keys", "vcs_tokens", "ai_keys",
                  "chat_tokens", "urls_with_creds", "jwt", "assignments", "env_files")
    findings = dict((x, []) for x in categories)
    entropy_items = []
    scanned = skipped = total_bytes = 0
    for rel, filename in candidates:
        try:
            size = os.path.getsize(filename)
            if size > max_bytes:
                skipped += 1
                continue
            with open(filename, "rb") as stream:
                data = stream.read()
            if b"\x00" in data[:8192]:
                skipped += 1
                continue
            text = data.decode("utf-8", "replace")
        except (OSError, UnicodeError):
            skipped += 1
            continue
        scanned += 1
        total_bytes += len(data)
        lines = text.splitlines() or [""]
        for category, regex_list in regexes.items():
            if category in ("hex", "base64"):
                for regex in regex_list:
                    for match in regex.finditer(text):
                        value = match.group(0)
                        threshold = 4.5
                        if _entropy(value) >= threshold:
                            line = text.count("\n", 0, match.start()) + 1
                            if not any(rx.search(value) for rx in allow) and _fingerprint(rel, category, value) not in baseline:
                                entropy_items.append({"rel": rel, "line": line, "rule": category, "match": value})
                continue
            for regex in regex_list:
                for match in regex.finditer(text):
                    value = match.group(2) if category == "assignments" else match.group(1) if category == "urls_with_creds" else match.group(0)
                    if category == "assignments" and (_placeholder(value) or _entropy(value) < 3.0):
                        continue
                    if category == "urls_with_creds" and _placeholder(value):
                        continue
                    item = _finding(rel, text.count("\n", 0, match.start()) + 1, category, value, allow, baseline)
                    if item:
                        findings[category].append(item)
        base = os.path.basename(rel)
        if (base == ".env" or base.startswith(".env.")) and not re.search(r"\.(?:example|sample|template|dist|defaults)$", base, re.I):
            if re.search(r"(?m)^\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*[^\s#]+", text):
                fake = re.search(r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^\s#]+)", text)
                item = _finding(rel, text.count("\n", 0, fake.start()) + 1, "env_files", fake.group(2), allow, baseline)
                if item:
                    findings["env_files"].append(item)
    total_findings = sum(len(x) for x in findings.values())
    rep.fact("files_scanned", scanned)
    rep.fact("files_skipped", skipped)
    rep.fact("bytes_scanned", total_bytes)
    rep.fact("findings", total_findings)
    fail_ids = ("private_keys", "cloud_keys", "vcs_tokens", "ai_keys",
                "chat_tokens", "urls_with_creds")
    for cid in fail_ids:
        items = findings[cid]
        rep.ok(cid, "No %s findings" % cid.replace("_", " "), not items, _detail(items))
    rep.soft("jwt", "No JWT-shaped strings found", not findings["jwt"], _detail(findings["jwt"]))
    rep.soft("assignments", "No high-entropy credential assignments found", not findings["assignments"], _detail(findings["assignments"]))
    rep.soft("env_files", "No non-example environment files contain assignments", not findings["env_files"], _detail(findings["env_files"]))
    rep.info("high_entropy", "High-entropy runs found: %d" % len(entropy_items), _detail(entropy_items))
    return rep
