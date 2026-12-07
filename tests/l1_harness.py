"""L1: auto-mode guard coverage for Claude, Codex, Gemini, Cursor and Copilot."""
import json
import os
import shutil
import tempfile

from common import FX, HOOKS, TMP, check, sh


def _replace(value, project, subfolder):
    if isinstance(value, str):
        return value.replace("{PROJECT}", project).replace("{SUBFOLDER}", subfolder)
    if isinstance(value, list):
        return [_replace(x, project, subfolder) for x in value]
    if isinstance(value, dict):
        return {k: _replace(v, project, subfolder) for k, v in value.items()}
    return value


def _kind(case):
    payload = case.get("payload")
    if isinstance(payload, str):
        return "malformed"
    if not isinstance(payload, dict):
        return "malformed"
    text = json.dumps(payload, separators=(",", ":"))
    if "command" in payload:
        return "shell"
    if "tool_input" in payload:
        ti = payload.get("tool_input")
        if isinstance(ti, dict) and ("command" in ti or "cmd" in ti or "script" in ti):
            return "shell"
    if "toolArgs" in payload or "ToolArgs" in payload:
        try:
            args = json.loads(payload.get("toolArgs") or payload.get("ToolArgs"))
        except (TypeError, ValueError):
            args = {}
        if isinstance(args, dict) and any(k in args for k in ("command", "cmd", "script")):
            return "shell"
    if any(k in text for k in ("file_path", "filePath", "path", "patch", "paths")):
        return "file"
    return "envelope"


def _payload(case, project):
    subfolder = os.path.join(project, "subfolder")
    return _replace(case.get("payload"), project, subfolder)


def _env(case, project, home):
    env = dict(os.environ)
    env.pop("CLAUDE_PROJECT_DIR", None)
    env.pop("GEMINI_PROJECT_DIR", None)
    env["HOME"] = home
    for key, value in (case.get("env") or {}).items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = _replace(value, project, os.path.join(project, "subfolder"))
    return env


def _run_case(case, project, home, hook):
    raw = case.get("payload")
    if isinstance(raw, str):
        stdin = raw
    else:
        stdin = json.dumps(_payload(case, project), separators=(",", ":"))
    cwd = project if case.get("cwd") != "subfolder" else os.path.join(project, "subfolder")
    rc, out, err = sh(["bash", hook, case["mode"]], cwd=cwd, env=_env(case, project, home), inp=stdin, timeout=30)
    want = 2 if case.get("expect") == "block" else 0
    return rc, out, err, want


def l1():
    path = os.path.join(FX, "guard_harness.jsonl")
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    project = tempfile.mkdtemp(prefix="l1-harness-", dir=TMP)
    home = os.path.join(project, "home")
    os.makedirs(os.path.join(project, "subfolder"), exist_ok=True)
    os.makedirs(home, exist_ok=True)
    os.makedirs(os.path.join(project, "src"), exist_ok=True)
    os.makedirs(os.path.join(project, "docs"), exist_ok=True)
    shutil.copytree(HOOKS, os.path.join(project, ".claude", "hooks"))
    hook = os.path.join(project, ".claude", "hooks", "guard.sh")

    groups = {}
    failures = {}
    known = []
    for case in rows:
        rc, out, err, want = _run_case(case, project, home, hook)
        ok = rc == want
        key = (case.get("harness", "unknown"), _kind(case), case.get("expect", "unknown"))
        groups.setdefault(key, []).append(case["id"])
        if not ok:
            if case.get("known_gap"):
                known.append((case["id"], case, rc, err))
            else:
                failures.setdefault(key, []).append("%s(rc=%s,want=%s)" % (case["id"], rc, want))

    for (harness, kind, expect), ids in sorted(groups.items()):
        key = (harness, kind, expect)
        bad = failures.get(key, [])
        label = "%s %s %s" % (harness.replace("_", " "), kind, expect)
        check("L1.harness.%s.%s.%s" % (harness, kind, expect),
              "Guard auto: %s (%d cases)" % (label, len(ids)), not bad,
              "failing case ids: %s" % ", ".join(bad))

    if known:
        # No current fixture is marked known_gap. Keep this branch explicit so a deliberate,
        # documented guard gap is visible without silently turning it into an ordinary failure.
        detail = []
        for cid, case, rc, err in known:
            detail.append("%s rc=%s stderr=%s" % (cid, rc, err.strip()[:180]))
        check("L1.harness.known_gaps", "Known guard gaps (INFO): %d" % len(known), True, "; ".join(detail))
