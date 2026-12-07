"""ees worker: run jobs that an orchestrator puts into a private git repository (the queue).

The machine that runs the worker only makes outbound git connections. A job never carries a command line or a path:
it names a project and an agent profile from the local config (worker.json in the EES home) and the worker builds the
command itself, without a shell. Results go back into the same repository as small text files.

Queue layout (repository root):
  jobs/<id>.json            written by the orchestrator
  claims/<id>.json          written by the worker that takes the job
  results/<id>/result.json  status and numbers
  results/<id>/output.txt   bounded, redacted end of the output
  cancel/<id>               asks the worker to stop this job
  STOP                      no worker takes a new job while this file exists
  workers/<name>.json       last sign of life of a worker

Standard library only. Python 3.8+.
"""
import argparse
import datetime
import json
import os
import re
import signal
import subprocess
import sys
import time

SCHEMA = 1
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
KINDS = ("ees", "agent")
FINAL = ("succeeded", "failed", "rejected", "expired", "timeout", "cancelled")
EES_ALLOW = ["version", "doctor", "selftest", "team", "check", "harness status", "harness list"]
DEFAULTS = {"schema": SCHEMA, "worker": "", "queue": "", "poll_s": 30, "cancel_poll_s": 20, "heartbeat_s": 600,
            "max_timeout_s": 3600, "max_output_bytes": 60000, "max_prompt_chars": 20000,
            "kinds": ["ees"], "ees_allow": list(EES_ALLOW), "projects": {}, "agents": {}}
_REDACT = re.compile(
    "sk" + r"-ant-[A-Za-z0-9_-]{8,}|" + "sk" + r"-(?:proj-|or-v1-)?[A-Za-z0-9_-]{20,}|"
    + "gh" + r"[pousr]_[A-Za-z0-9]{20,}|" + "github" + r"_pat_[A-Za-z0-9_]{20,}|" + "glpat" + r"-[A-Za-z0-9_-]{20,}|"
    + "hf" + r"_[A-Za-z0-9]{20,}|" + "gsk" + r"_[A-Za-z0-9]{20,}|" + "xox" + r"[abprs]-[A-Za-z0-9-]{10,}|"
    + r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|"
    + r"-{5}BEGIN [A-Z ]*PRIVATE " + r"KEY-{5}[\s\S]*?(?:-{5}END [A-Z ]*PRIVATE " + r"KEY-{5}|\Z)|"
    + r"(?<=://)[^\s/:@]+:[^\s/@]+(?=@)")


class WorkerError(Exception):
    pass


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def stamp(t=None):
    return (t or now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_stamp(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def redact(text):
    return _REDACT.sub("<redacted>", text)


def home_dir(home=None):
    return os.path.abspath(home or os.environ.get("EES_HOME") or os.path.join(os.path.expanduser("~"), ".ees"))


def config_path(home):
    return os.path.join(home, "worker.json")


def state_dir(home):
    return os.path.join(home, "worker")


def load_config(home):
    path = config_path(home)
    if not os.path.isfile(path):
        raise WorkerError("no worker config at %s; run: ees worker init --queue <git url or folder>" % path)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise WorkerError("worker config is not readable JSON: %s" % e)
    if not isinstance(data, dict):
        raise WorkerError("worker config must be a JSON object")
    cfg = dict(DEFAULTS)
    cfg.update(data)
    for key in ("projects", "agents"):
        if not isinstance(cfg[key], dict):
            raise WorkerError("worker config: %s must be an object" % key)
    return cfg


def save_config(home, cfg):
    os.makedirs(home, exist_ok=True)
    with open(config_path(home), "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, indent=1, sort_keys=True)
        f.write("\n")


# ---------------------------------------------------------------- git

def git(queue, *args, **kw):
    """(exit code, combined output). Never prompts for a password."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        p = subprocess.run(["git", "-C", queue] + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=kw.get("timeout", 120), env=env)
    except subprocess.TimeoutExpired:
        return 124, "git %s timed out" % args[0]
    except OSError as e:
        return 127, "git could not be started: %s" % e
    return p.returncode, redact(p.stdout.decode("utf-8", "replace").strip())


def branch(queue):
    rc, out = git(queue, "symbolic-ref", "--short", "HEAD")
    return out if rc == 0 and out else "main"


def sync(queue):
    """Make the local clone equal to the remote branch. (ok, reason)."""
    rc, out = git(queue, "fetch", "-q", "origin")
    if rc != 0:
        return False, "git fetch failed: %s" % out[-300:]
    rc, out = git(queue, "reset", "-q", "--hard", "origin/" + branch(queue))
    if rc != 0:
        return False, "git reset failed: %s" % out[-300:]
    git(queue, "clean", "-q", "-fd")
    return True, ""


def publish(queue, files, message, must_not_exist=None, attempts=4):
    """Write files {relative path: text}, commit and push; start again from the remote state when the push loses a
    race. (True, "") on success, (False, "exists") when must_not_exist is already there, (False, reason) otherwise."""
    last = ""
    for _ in range(attempts):
        ok, why = sync(queue)
        if not ok:
            last = why
            time.sleep(1)
            continue
        if must_not_exist and os.path.exists(os.path.join(queue, must_not_exist)):
            return False, "exists"
        for rel, text in files.items():
            full = os.path.join(queue, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        git(queue, "add", "-A")
        rc, out = git(queue, "status", "--porcelain")
        if rc == 0 and not out:
            return True, ""
        rc, out = git(queue, "-c", "user.name=ees-worker", "-c", "user.email=ees-worker@localhost",
                      "commit", "-q", "-m", message)
        if rc != 0:
            last = "git commit failed: %s" % out[-300:]
            continue
        rc, out = git(queue, "push", "-q", "origin", "HEAD:" + branch(queue))
        if rc == 0:
            return True, ""
        last = "git push failed: %s" % out[-300:]
    return False, last


# ---------------------------------------------------------------- jobs

def _dump(data):
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def job_ids(queue):
    folder = os.path.join(queue, "jobs")
    if not os.path.isdir(folder):
        return []
    return sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json"))


def result_of(queue, jid):
    return _read_json(os.path.join(queue, "results", jid, "result.json"))


def ees_args_error(args, allow):
    if not isinstance(args, list) or not 1 <= len(args) <= 16 or not all(isinstance(x, str) and 0 < len(x) <= 300 for x in args):
        return "args must be a list of 1 to 16 short strings"
    if args[0] not in allow and " ".join(args[:2]) not in allow:
        return "ees %s is not in ees_allow of this worker" % " ".join(args[:2])
    for x in args:
        if "\x00" in x or "\n" in x or "\r" in x:
            return "args must not contain control characters"
        value = x.split("=", 1)[1] if x.startswith("--") and "=" in x else x
        if value.startswith(("/", "~", "\\")) or re.match(r"^[A-Za-z]:", value) or ".." in value.replace("\\", "/").split("/"):
            return "paths must stay inside the project: %s" % x
    return ""


def validate(job, jid, cfg, at=None):
    """("", "") when the job may run, else (status, reason) with status rejected or expired."""
    if not isinstance(job, dict):
        return "rejected", "the job file is not a JSON object"
    if job.get("schema") != SCHEMA:
        return "rejected", "schema must be %d" % SCHEMA
    if not ID_RE.match(jid) or job.get("id") != jid:
        return "rejected", "id must match the file name and the pattern [a-z0-9][a-z0-9._-]{2,63}"
    kind = job.get("kind")
    if kind not in KINDS:
        return "rejected", "kind must be one of: %s" % ", ".join(KINDS)
    if kind not in cfg.get("kinds", []):
        return "rejected", "kind %s is switched off on this worker" % kind
    project = job.get("project")
    if not isinstance(project, str) or project not in cfg["projects"]:
        return "rejected", "project is not a name from the worker's project list"
    if not os.path.isdir(str(cfg["projects"][project])):
        return "rejected", "the folder of project %s does not exist on this machine" % project
    if kind == "ees":
        why = ees_args_error(job.get("args"), cfg.get("ees_allow", []))
        if why:
            return "rejected", why
    else:
        template = cfg["agents"].get(job.get("agent")) if isinstance(job.get("agent"), str) else None
        if not template:
            return "rejected", "agent is not a name from the worker's agent list"
        if not isinstance(template, list) or not all(isinstance(x, str) for x in template) or not any("{prompt}" in x for x in template):
            return "rejected", "the agent profile on the worker is not a list of words with {prompt}"
        prompt = job.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > int(cfg["max_prompt_chars"]) or "\x00" in prompt:
            return "rejected", "prompt must be text of 1 to %d characters" % int(cfg["max_prompt_chars"])
        if prompt.lstrip().startswith("-"):
            return "rejected", "prompt must not start with a hyphen (an agent program could read it as an option)"
    for key, low, high in (("timeout_s", 1, int(cfg["max_timeout_s"])), ("max_output_bytes", 200, int(cfg["max_output_bytes"]))):
        value = job.get(key, high if key == "max_output_bytes" else min(900, high))
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            return "rejected", "%s must be a whole number from %d to %d" % (key, low, high)
    if job.get("approval", "none") not in ("none", "required"):
        return "rejected", "approval must be none or required"
    if job.get("not_after") is not None:
        try:
            deadline = parse_stamp(str(job["not_after"]))
        except ValueError:
            return "rejected", "not_after must look like 2026-12-31T17:00:00Z"
        if (at or now()) > deadline:
            return "expired", "the deadline %s has passed" % job["not_after"]
    return "", ""


def build_command(job, cfg, root):
    project = os.path.abspath(str(cfg["projects"][job["project"]]))
    if job["kind"] == "ees":
        return [sys.executable, os.path.join(root, "bin", "ees")] + list(job["args"]), project
    return [part.replace("{prompt}", job["prompt"]) for part in cfg["agents"][job["agent"]]], project


def _kill(proc):
    for sig, wait in ((signal.SIGTERM, 5), (signal.SIGKILL, 5)):
        try:
            os.killpg(proc.pid, sig)
        except OSError:
            pass
        try:
            proc.wait(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue


def execute(argv, cwd, timeout_s, log_path, cancelled=None, poll_s=20):
    """Run argv without a shell. (status, exit code, reason, seconds)."""
    started = time.time()
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "wb") as log:
        try:
            proc = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
        except OSError as e:
            return "failed", None, "the command could not be started: %s" % e, time.time() - started
        status, reason, check_at = None, "", started + poll_s
        while True:
            try:
                proc.wait(timeout=0.5)
                break
            except subprocess.TimeoutExpired:
                pass
            t = time.time()
            if t - started > timeout_s:
                status, reason = "timeout", "stopped after %d seconds" % timeout_s
            elif cancelled and t >= check_at:
                check_at = t + poll_s
                if cancelled():
                    status, reason = "cancelled", "a cancel file was found in the queue"
            if status:
                _kill(proc)
                break
    if status is None:
        status = "succeeded" if proc.returncode == 0 else "failed"
        reason = "" if proc.returncode == 0 else "exit code %s" % proc.returncode
    return status, proc.returncode, reason, time.time() - started


def tail(path, limit):
    """(text of the last `limit` bytes, total bytes, truncated)."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            f.seek(max(0, size - limit))
            data = f.read()
    except OSError:
        return "", 0, False
    return redact(data.decode("utf-8", "replace")), size, size > limit


def kit_version(root):
    try:
        with open(os.path.join(root, "VERSION"), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "unknown"


def heartbeat(cfg, root, state, job=None):
    return {"workers/%s.json" % cfg["worker"]: _dump({
        "schema": SCHEMA, "worker": cfg["worker"], "time": stamp(), "state": state, "job": job,
        "kit_version": kit_version(root), "kinds": sorted(cfg.get("kinds", [])),
        "projects": sorted(cfg["projects"]), "agents": sorted(cfg["agents"])})}


def _result(cfg, root, jid, status, reason, **more):
    data = {"schema": SCHEMA, "id": jid, "status": status, "reason": reason, "worker": cfg["worker"],
            "kit_version": kit_version(root), "finished": stamp()}
    data.update(more)
    return data


def _approved(home, jid):
    return os.path.isfile(os.path.join(state_dir(home), "approved", jid))


def _stopped(home, queue):
    return os.path.isfile(os.path.join(state_dir(home), "STOP")) or os.path.isfile(os.path.join(queue, "STOP"))


def _run_and_report(cfg, home, root, queue, jid, job):
    limit = int(job.get("max_output_bytes", cfg["max_output_bytes"]))
    timeout_s = int(job.get("timeout_s", min(900, int(cfg["max_timeout_s"]))))
    argv, cwd = build_command(job, cfg, root)
    log_path = os.path.join(state_dir(home), "logs", jid + ".log")
    br = branch(queue)

    def cancelled():
        if git(queue, "fetch", "-q", "origin")[0] != 0:
            return False
        return git(queue, "cat-file", "-e", "origin/%s:cancel/%s" % (br, jid))[0] == 0

    started = stamp()
    status, code, reason, seconds = execute(argv, cwd, timeout_s, log_path, cancelled, int(cfg["cancel_poll_s"]))
    text, size, cut = tail(log_path, limit)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    data = _result(cfg, root, jid, status, reason, exit_code=code, started=started, seconds=round(seconds, 1),
                   kind=job["kind"], project=job["project"], output_bytes=size, truncated=cut,
                   summary="\n".join(lines[-10:])[-1000:])
    files = {"results/%s/result.json" % jid: _dump(data),
             "results/%s/output.txt" % jid: text if text.endswith("\n") or not text else text + "\n"}
    files.update(heartbeat(cfg, root, "idle"))
    ok, why = publish(queue, files, "worker %s: %s %s" % (cfg["worker"], jid, status))
    if not ok:
        raise WorkerError("the result of %s could not be pushed (%s); the full output is in %s" % (jid, why, log_path))
    return status


def once(home, root):
    """Handle at most one job. Returns a short state text: idle, stopped, offline: ..., or <id>: <status>."""
    cfg = load_config(home)
    queue = cfg["queue"]
    if not cfg.get("worker") or not queue or not os.path.isdir(os.path.join(queue, ".git")):
        raise WorkerError("the worker config names no worker or no local queue clone; run: ees worker init")
    ok, why = sync(queue)
    if not ok:
        return "offline: %s" % why
    beat_file = os.path.join(state_dir(home), "heartbeat.json")
    last = _read_json(beat_file) or {}

    def beat(state):
        if last.get("state") == state and time.time() - float(last.get("at", 0)) < float(cfg["heartbeat_s"]):
            return
        if publish(queue, heartbeat(cfg, root, state), "worker %s: %s" % (cfg["worker"], state))[0]:
            os.makedirs(state_dir(home), exist_ok=True)
            with open(beat_file, "w", encoding="utf-8") as f:
                json.dump({"state": state, "at": time.time()}, f)

    if _stopped(home, queue):
        beat("stopped")
        return "stopped"
    mine = cfg["worker"]
    for jid in job_ids(queue):
        res = result_of(queue, jid)
        claim = _read_json(os.path.join(queue, "claims", jid + ".json"))
        if res is not None and not (isinstance(res, dict) and res.get("status") == "approval_pending"
                                    and res.get("worker") == mine and _approved(home, jid)):
            continue
        if res is None and claim is not None:
            if isinstance(claim, dict) and claim.get("worker") == mine:
                # this worker took the job and stopped before it could report: say so instead of leaving it open
                files = {"results/%s/result.json" % jid: _dump(_result(
                    cfg, root, jid, "failed", "interrupted: the worker stopped while this job was running; queue it again under a new id"))}
                ok, why = publish(queue, files, "worker %s: %s interrupted" % (mine, jid))
                return "%s: failed" % jid if ok else "offline: %s" % why
            continue
        if res is None:
            files = {"claims/%s.json" % jid: _dump({"schema": SCHEMA, "id": jid, "worker": mine, "claimed": stamp()})}
            files.update(heartbeat(cfg, root, "running", jid))
            ok, why = publish(queue, files, "worker %s: claim %s" % (mine, jid), must_not_exist=os.path.join("claims", jid + ".json"))
            if not ok and why == "exists":
                continue
            if not ok:
                return "offline: %s" % why
        job = _read_json(os.path.join(queue, "jobs", jid + ".json"))
        status, reason = validate(job, jid, cfg)
        if not status and job.get("approval", "none") == "required" and not _approved(home, jid):
            status, reason = "approval_pending", "waiting for the owner: run `ees worker approve %s` on the worker machine" % jid
        if status:
            files = {"results/%s/result.json" % jid: _dump(_result(cfg, root, jid, status, reason))}
            ok, why = publish(queue, files, "worker %s: %s %s" % (mine, jid, status))
            if not ok:
                return "offline: %s" % why
            return "%s: %s" % (jid, status)
        return "%s: %s" % (jid, _run_and_report(cfg, home, root, queue, jid, job))
    beat("idle")
    return "idle"


def run(home, root, max_jobs=0, max_seconds=0, out=sys.stdout):
    cfg = load_config(home)
    os.makedirs(state_dir(home), exist_ok=True)
    lock_path = os.path.join(state_dir(home), "lock")
    lock = open(lock_path, "w")
    try:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError:
        pass
    except OSError:
        raise WorkerError("another ees worker is already running with this home (%s)" % lock_path)
    started, done = time.time(), 0
    try:
        while True:
            try:
                state = once(home, root)
            except WorkerError as e:
                state = "error: %s" % e
            out.write("%s  %s\n" % (stamp(), state))
            out.flush()
            if ":" in state and not state.startswith(("offline", "error")):
                done += 1
                if max_jobs and done >= max_jobs:
                    return 0
                continue
            if max_seconds and time.time() - started >= max_seconds:
                return 0
            time.sleep(max(1, int(cfg["poll_s"])))
    except KeyboardInterrupt:
        return 130
    finally:
        lock.close()


# ---------------------------------------------------------------- commands

def cmd_init(a, home, root):
    path = config_path(home)
    if os.path.exists(path) and not a.force:
        raise WorkerError("%s exists; use --force to write it again (projects and agents are kept)" % path)
    old = _read_json(path) if os.path.exists(path) else {}
    name = a.name or (old or {}).get("worker") or re.sub(r"[^A-Za-z0-9._-]", "-", os.uname().nodename)[:40] or "worker"
    if not NAME_RE.match(name):
        raise WorkerError("the worker name may hold letters, digits, dot, underscore and hyphen (at most 40)")
    source = a.queue
    if os.path.isdir(os.path.join(source, ".git")):
        queue = os.path.abspath(source)
    else:
        queue = os.path.join(state_dir(home), "queue")
        if not os.path.isdir(os.path.join(queue, ".git")):
            os.makedirs(state_dir(home), exist_ok=True)
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
            p = subprocess.run(["git", "clone", "-q", source, queue], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, env=env)
            if p.returncode != 0:
                raise WorkerError("git clone failed: %s" % redact(p.stdout.decode("utf-8", "replace").strip())[-400:])
    if git(queue, "rev-parse", "-q", "--verify", "HEAD")[0] != 0:
        with open(os.path.join(queue, "README.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write("# EES job queue\n\nPrivate queue between an orchestrator and `ees worker`. Folders: jobs, claims, results, cancel, workers.\n"
                    "A file named STOP in this folder stops every worker from taking new jobs.\n")
        git(queue, "symbolic-ref", "HEAD", "refs/heads/main")
        git(queue, "add", "-A")
        git(queue, "-c", "user.name=ees-worker", "-c", "user.email=ees-worker@localhost", "commit", "-q", "-m", "queue: first commit")
        rc, out = git(queue, "push", "-q", "-u", "origin", "HEAD:" + branch(queue))
        if rc != 0:
            raise WorkerError("the first push to the queue failed: %s" % out[-400:])
    cfg = dict(DEFAULTS)
    cfg.update({k: v for k, v in (old or {}).items() if k in DEFAULTS})
    cfg.update({"worker": name, "queue": queue})
    save_config(home, cfg)
    print("worker %s is set up. Queue clone: %s\nConfig: %s" % (name, queue, path))
    print("Next: ees worker project <name> <folder>   then: ees worker once   (or: ees worker run)")
    return 0


def cmd_project(a, home, root):
    cfg = load_config(home)
    if a.remove:
        cfg["projects"].pop(a.name, None)
    else:
        if not NAME_RE.match(a.name):
            raise WorkerError("a project name may hold letters, digits, dot, underscore and hyphen (at most 40)")
        if not a.path or not os.path.isdir(a.path):
            raise WorkerError("give an existing folder for project %s" % a.name)
        cfg["projects"][a.name] = os.path.abspath(a.path)
    save_config(home, cfg)
    print("projects: %s" % (", ".join("%s=%s" % kv for kv in sorted(cfg["projects"].items())) or "none"))
    return 0


def cmd_agent(a, home, root):
    cfg = load_config(home)
    if a.remove:
        cfg["agents"].pop(a.name, None)
        if not cfg["agents"] and "agent" in cfg["kinds"]:
            cfg["kinds"].remove("agent")
    else:
        words = [w for w in a.command if w != "--"]
        if not NAME_RE.match(a.name) or not words or not any("{prompt}" in w for w in words):
            raise WorkerError("usage: ees worker agent <name> -- <program> <words with {prompt}>, for example: "
                              "ees worker agent claude -- claude -p {prompt}")
        cfg["agents"][a.name] = words
        if "agent" not in cfg["kinds"]:
            cfg["kinds"].append("agent")
    save_config(home, cfg)
    print("agents: %s; kinds: %s" % (", ".join(sorted(cfg["agents"])) or "none", ", ".join(sorted(cfg["kinds"]))))
    return 0


def status(home, root):
    cfg = load_config(home)
    queue = cfg["queue"]
    ok, why = sync(queue) if os.path.isdir(os.path.join(queue, ".git")) else (False, "no local queue clone")
    jobs = []
    for jid in job_ids(queue) if ok else []:
        res = result_of(queue, jid)
        claim = _read_json(os.path.join(queue, "claims", jid + ".json"))
        jobs.append({"id": jid, "state": (res or {}).get("status") if isinstance(res, dict) else ("claimed" if claim else "queued"),
                     "worker": (res or claim or {}).get("worker") if isinstance(res or claim or {}, dict) else None})
    return {"worker": cfg["worker"], "queue": queue, "online": ok, "problem": why, "stopped": _stopped(home, queue) if ok else None,
            "kinds": sorted(cfg["kinds"]), "projects": cfg["projects"], "agents": sorted(cfg["agents"]),
            "limits": {"max_timeout_s": cfg["max_timeout_s"], "max_output_bytes": cfg["max_output_bytes"], "poll_s": cfg["poll_s"]},
            "jobs": jobs}


def cmd_status(a, home, root):
    data = status(home, root)
    if a.json:
        print(json.dumps(data, indent=1, sort_keys=True))
        return 0
    print("worker %s  queue %s  %s%s" % (data["worker"], data["queue"], "online" if data["online"] else "OFFLINE (%s)" % data["problem"],
                                        "  STOPPED" if data["stopped"] else ""))
    print("kinds: %s   projects: %s   agents: %s" % (", ".join(data["kinds"]), ", ".join(sorted(data["projects"])) or "none",
                                                   ", ".join(data["agents"]) or "none"))
    for j in data["jobs"][-20:]:
        print("  %-40s %s" % (j["id"], j["state"]))
    if not data["jobs"]:
        print("  no jobs in the queue")
    return 0


def cmd_approve(a, home, root):
    if not ID_RE.match(a.id):
        raise WorkerError("not a job id: %s" % a.id)
    folder = os.path.join(state_dir(home), "approved")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, a.id), "w", encoding="utf-8") as f:
        f.write(stamp() + "\n")
    print("job %s is approved on this machine; the worker runs it on its next round" % a.id)
    return 0


def cmd_stop(a, home, root):
    os.makedirs(state_dir(home), exist_ok=True)
    path = os.path.join(state_dir(home), "STOP")
    if a.action == "stop":
        with open(path, "w", encoding="utf-8") as f:
            f.write(stamp() + "\n")
        print("the worker takes no new job until: ees worker start")
    else:
        if os.path.exists(path):
            os.remove(path)
        print("the worker takes jobs again")
    return 0


def cmd_submit(a, home, root):
    cfg = load_config(home)
    job = {"schema": SCHEMA, "id": a.id, "kind": a.kind, "project": a.project, "approval": a.approval,
           "created": stamp(), "created_by": a.by}
    if a.kind == "ees":
        job["args"] = [w for w in a.args if w != "--"]
    else:
        job["agent"] = a.agent
        if a.prompt_file:
            with open(a.prompt_file, encoding="utf-8") as f:
                job["prompt"] = f.read()
        else:
            job["prompt"] = a.prompt or ""
    if a.timeout:
        job["timeout_s"] = a.timeout
    if a.not_after:
        job["not_after"] = a.not_after
    if not ID_RE.match(a.id):
        raise WorkerError("a job id is 3 to 64 characters: lower-case letters, digits, dot, underscore, hyphen")
    ok, why = publish(cfg["queue"], {"jobs/%s.json" % a.id: _dump(job)}, "job %s" % a.id,
                      must_not_exist=os.path.join("jobs", a.id + ".json"))
    if not ok:
        raise WorkerError("the job was not queued: %s" % ("a job with this id exists" if why == "exists" else why))
    print("queued job %s" % a.id)
    return 0


def cmd_result(a, home, root):
    cfg = load_config(home)
    ok, why = sync(cfg["queue"])
    if not ok:
        raise WorkerError(why)
    res = result_of(cfg["queue"], a.id)
    if res is None:
        print("no result for %s yet" % a.id)
        return 1
    print(json.dumps(res, indent=1, sort_keys=True))
    return 0


def _parser():
    ap = argparse.ArgumentParser(prog="ees worker", description="Run jobs from a private git queue on this machine.")
    ap.add_argument("--home", help="EES home folder (default: $EES_HOME or ~/.ees)")
    sub = ap.add_subparsers(dest="action")
    s = sub.add_parser("init", help="connect this machine to a queue repository")
    s.add_argument("--queue", required=True, help="git URL of the private queue repository, or a folder that is a clone of it")
    s.add_argument("--name")
    s.add_argument("--force", action="store_true")
    s = sub.add_parser("project", help="allow a project folder under a name")
    s.add_argument("name")
    s.add_argument("path", nargs="?")
    s.add_argument("--remove", action="store_true")
    s = sub.add_parser("agent", help="allow an agent command under a name; the words after -- must hold {prompt}")
    s.add_argument("name")
    s.add_argument("--remove", action="store_true")
    s.add_argument("command", nargs=argparse.REMAINDER)
    sub.add_parser("once", help="handle at most one job, then exit")
    s = sub.add_parser("run", help="keep polling the queue")
    s.add_argument("--max-jobs", type=int, default=0)
    s.add_argument("--max-seconds", type=int, default=0)
    s = sub.add_parser("status", help="config and queue state")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("approve", help="allow a job that asks for approval")
    s.add_argument("id")
    sub.add_parser("stop", help="take no new job (local switch)")
    sub.add_parser("start", help="take jobs again")
    s = sub.add_parser("submit", help="put a job into the queue (for a first test without an orchestrator)")
    s.add_argument("--id", required=True)
    s.add_argument("--kind", choices=KINDS, default="ees")
    s.add_argument("--project", required=True)
    s.add_argument("--agent")
    s.add_argument("--prompt")
    s.add_argument("--prompt-file")
    s.add_argument("--timeout", type=int)
    s.add_argument("--approval", choices=("none", "required"), default="none")
    s.add_argument("--not-after")
    s.add_argument("--by", default="owner")
    s.add_argument("args", nargs=argparse.REMAINDER)
    s = sub.add_parser("result", help="print the result of a job")
    s.add_argument("id")
    return ap


def main(argv, root):
    try:
        a = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    if not a.action:
        _parser().print_help(sys.stderr)
        return 2
    home = home_dir(a.home)
    try:
        if a.action == "once":
            print(once(home, root))
            return 0
        if a.action == "run":
            return run(home, root, a.max_jobs, a.max_seconds)
        if a.action in ("stop", "start"):
            return cmd_stop(a, home, root)
        return {"init": cmd_init, "project": cmd_project, "agent": cmd_agent, "status": cmd_status, "approve": cmd_approve,
                "submit": cmd_submit, "result": cmd_result}[a.action](a, home, root)
    except WorkerError as e:
        print("ees worker: %s" % e, file=sys.stderr)
        return 1
