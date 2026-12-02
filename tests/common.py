"""Shared helpers for the EES Fable MAX tests (stdlib only)."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EES = [sys.executable, os.path.join(ROOT, "bin", "ees")]
HOOKS = os.path.join(ROOT, "kit", ".claude", "hooks")
FX = os.path.join(ROOT, "tests", "fixtures")
RES = []
TMP = tempfile.mkdtemp(prefix="ees-test-")


def check(cid, name, ok, detail="", critical=False):
    RES.append({"id": cid, "layer": cid.split(".")[0], "name": name, "status": "PASS" if ok else "FAIL",
                "critical": bool(critical), "detail": "" if ok else str(detail)[:700]})
    return ok


def sh(cmd, cwd=None, env=None, inp=None, timeout=240):
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, input=inp, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


def stubs(name, claude="2.1.331", auth_rc=1, bwrap=True, node="v24.23.0"):
    d = os.path.join(TMP, "stubs-" + name)
    os.makedirs(d, exist_ok=True)

    def w(fn, body):
        p = os.path.join(d, fn)
        open(p, "w").write("#!/bin/sh\n" + body + "\n")
        os.chmod(p, 0o755)
    if claude:
        w("claude", 'case "$1" in\n  --version) echo "%s (Claude Code)" ;;\n  auth) echo "Not logged in"; exit %d ;;\n'
                    '  *) echo "STUB_CLAUDE_ARGS $*" ;;\nesac' % (claude, auth_rc))
    if bwrap:
        w("bwrap", "exit 0")
    w("socat", "exit 0")
    if node:
        w("node", 'echo "%s"' % node)
    return d


def env_for(home, stub_dir, extra=None):
    e = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE_", "EES_", "GIT_"))}
    e.update(HOME=home, PATH=stub_dir + os.pathsep + os.environ.get("PATH", ""), EES_HOME=os.path.join(home, ".ees"))
    e.update(extra or {})
    return e


def new_home(name, identity=True):
    h = os.path.join(TMP, "home-" + name)
    os.makedirs(h, exist_ok=True)
    if identity:
        open(os.path.join(h, ".gitconfig"), "w").write("[user]\n\tname = EES Test\n\temail = ees-test@example.invalid\n[init]\n\tdefaultBranch = main\n")
    return h


def load_guard(path=None):
    spec = importlib.util.spec_from_file_location("ees_guard_t", path or os.path.join(HOOKS, "ees_guard.py"))
    m = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    return m


