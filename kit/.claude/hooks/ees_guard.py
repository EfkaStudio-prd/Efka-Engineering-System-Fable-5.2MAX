#!/usr/bin/env python3
"""EES Fable MAX guard hooks for coding agents. Python 3.8+, stdlib only.

One guard for every harness that can run a command before a tool call. It reads the hook input of
Claude Code, Codex, Gemini CLI, Cursor and Copilot CLI (field names differ, see _norm).

Modes
  bash     PreToolUse for Bash: block irreversible, privileged, secret-reading or guard-tampering commands.
  files    PreToolUse for Read, Edit, Write, NotebookEdit: block secret files and protected paths.
  format   PostToolUse for Edit, Write: format the edited file when a formatter is present. Never blocks.
  session  SessionStart: print a short memory and guardrail status block. Never blocks.
  auto     Any pre-tool hook without a matcher: decide from the tool name and input whether it is a
           shell call or a file call, then check it. Other tools pass.

Exit 2 blocks the tool call and sends stderr to the agent. Exit 0 lets the normal permission flow continue.
bash, files and auto fail closed: unreadable input or an internal error blocks the call.
Limits: this is pattern matching. It cannot see inside scripts or interpreter one-liners.
The OS sandbox (bubblewrap) is the backstop, not this file.
"""
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

SAFE_RM = re.compile(r"^(\./)?(dist|build|out|node_modules|\.next|\.nuxt|\.turbo|\.svelte-kit|target|coverage|"
                     r"\.pytest_cache|__pycache__|\.mypy_cache|\.ruff_cache|\.venv|venv|tmp|\.cache|bin|obj)(/[A-Za-z0-9._/-]*)?$")
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "ash", "fish"}
INTERP = SHELLS | {"python", "python3", "node", "perl", "ruby", "php", "deno", "bun"}
DOWNLOADERS = {"curl", "wget", "fetch", "aria2c", "http", "https", "iwr"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "nice", "ionice", "stdbuf", "then", "do", "else", "elif", "if",
            "while", "until", "!", "{", "env", "xargs", "timeout", "setsid", "unbuffer", "chroot", "watch", "busybox",
            "toybox", "strace", "ltrace", "caffeinate", "npx", "bunx", "uvx", "pipx"}
PRIV = {"sudo", "doas", "pkexec", "su", "runas"}
WIN = {"cmd", "powershell", "pwsh", "wsl", "wslview", "explorer", "schtasks", "taskkill"}
DISK = {"fdisk", "parted", "diskpart", "shutdown", "reboot", "halt", "poweroff", "wipefs", "shred", "srm", "wipe"}
FLASH = {"avrdude", "esptool", "esptool.py", "stm32flash", "dfu-util", "openocd", "pyocd", "st-flash", "jlinkexe", "fastboot",
         "bossac", "picotool", "minicom", "picocom", "grbl-streamer", "pronsole", "printcore"}
PUBLISH = {
    "npm": {"publish", "unpublish", "deprecate"}, "pnpm": {"publish"}, "yarn": {"publish"}, "bun": {"publish"},
    "cargo": {"publish", "yank"}, "twine": {"upload"}, "uv": {"publish"}, "poetry": {"publish"}, "flit": {"publish"},
    "hatch": {"publish"}, "gem": {"push", "yank"}, "nuget": {"push", "delete"}, "docker": {"push"}, "podman": {"push"},
    "netlify": {"deploy"}, "wrangler": {"deploy", "publish"}, "firebase": {"deploy"}, "flyctl": {"deploy"}, "fly": {"deploy"},
    "railway": {"up"}, "kubectl": {"apply", "delete", "replace", "patch", "scale", "rollout", "drain"},
    "helm": {"install", "upgrade", "uninstall", "rollback", "delete"}, "terraform": {"apply", "destroy", "import", "state"},
    "tofu": {"apply", "destroy"}, "pulumi": {"up", "destroy"}, "ansible-playbook": {"*"}, "vercel": {"deploy", "--prod", "promote", "rollback", "remove"},
}
GH_DENY = {("repo", "delete"), ("repo", "archive"), ("repo", "rename"), ("release", "create"), ("release", "delete"),
           ("release", "upload"), ("release", "edit"), ("auth", "token"), ("auth", "refresh"), ("ssh-key", "add"),
           ("ssh-key", "delete"), ("gpg-key", "add"), ("gpg-key", "delete")}
DB_CLIENTS = {"psql", "mysql", "mariadb", "sqlite3", "sqlcmd", "mongosh", "mongo", "redis-cli", "prisma", "rails", "rake",
              "knex", "sequelize", "typeorm", "drizzle-kit", "alembic", "django-admin", "artisan", "manage.py", "dropdb"}
DB_BAD = re.compile(r"(?i)\bdrop\s+(database|schema|table)\b|\btruncate\s+table\b|migrate\s+reset|migrate:(fresh|reset)|"
                    r"db:(drop|reset)|--force-reset|--accept-data-loss|\bflush(all|db)\b|dropDatabase|^dropdb\b|manage\.py\s+flush")
SECRET_BASE = re.compile(r"(?i)^(\.env(\..+)?|id_(rsa|dsa|ecdsa|ed25519)(\.pub)?|.*\.(pem|pfx|p12|keystore|jks|kdbx)|"
                         r"credentials\.json|\.npmrc|\.netrc|\.pypirc|\.git-credentials|\.credentials\.json|"
                         r"service-account.*\.json|secrets?\.(json|ya?ml|toml))$")
SECRET_OK = re.compile(r"(?i)^(\.env\.(example|sample|template|dist|defaults)(\..+)?|id_[a-z0-9]+\.pub)$")
SECRET_DIR = re.compile(r"(^|/)((\.ssh|\.aws|\.gnupg|\.azure|\.config/(gh|gcloud|op))(/|$)|\.docker/config\.json$|\.kube/config$)")
SECRET_ENV = re.compile(r"\$\{?[A-Za-z0-9_]*(API_?KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|PRIVATE_KEY)[A-Za-z0-9_]*")
GUARDED = re.compile(r"(^|[\s/'\"=:])(\.claude/(hooks|settings)|\.ees/|\.git/hooks|\.codex/hooks|\.gemini/settings|"
                     r"\.cursor/hooks|\.github/hooks|opencode\.jsonc?)")
SHELL_TOOLS = re.compile(r"(?i)^(bash|shell|sh|zsh|powershell|pwsh|terminal|run_shell_command|run_terminal_cmd|run_in_terminal|"
                         r"runinterminal|execute_command|exec_command|local_shell|shell_command|unified_exec|exec|"
                         r"beforeshellexecution)$")
READ_TOOLS = re.compile(r"(?i)^(read|read_file|read_many_files|readfile|view|view_file|open_file|notebookread|cat|grep|glob|"
                        r"search|search_file_content|list_directory|ls|find|beforereadfile)$")
FILE_TOOLS = re.compile(r"(?i)^(read|write|edit|multiedit|notebookedit|notebookread|create|create_file|view|view_file|"
                        r"str_replace|str_replace_editor|str_replace_based_edit_tool|apply_patch|patch|write_file|read_file|"
                        r"read_many_files|replace|insert|delete_file|rename|move|editfile|writefile|readfile|beforereadfile)$")
CLAUDE_FILE_TOOLS = ("Read", "Edit", "Write", "NotebookEdit", "MultiEdit")
FILE_KEYS = ("file_path", "notebook_path", "path", "filePath", "absolute_path", "target_file", "filename", "file", "uri")
LIST_KEYS = ("paths", "file_paths", "files", "include")
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+?)\s*$|^\*\*\* Move to: (.+?)\s*$", re.M)
READERS = {"cat", "less", "more", "head", "tail", "ls", "ll", "stat", "wc", "file", "grep", "rg", "egrep", "fgrep", "diff",
           "cmp", "sha256sum", "md5sum", "tree", "jq", "bash", "sh", "python3", "python", "test", "[", "echo", "printf",
           "git", "find", "du", "realpath", "readlink", "basename", "dirname", "ees"}
AGENT_SWITCH = re.compile(r"(?i)dangerously-skip-permissions|bypassPermissions|allow-dangerously|--yolo\b|"
                          r"dangerously-bypass-approvals|dangerouslyDisableSandbox")
PIPE_DL = re.compile(r"(?i)(^|[\s;&|(])(bash|sh|zsh|dash|ksh|source|\.|eval|python3?|node|perl|ruby)(?=[\s<])[^;&|\n]*"
                     r"(<\(|\$\(|`)\s*(curl|wget)\b")
FORKBOMB = re.compile(r":\(\)\s*\{[^}]*:\s*\|\s*:[^}]*\}\s*;\s*:")
PUNCT = set(";&|()")
MSG = "EES guard blocked this: %s. If it is really needed, ask the user to run it themselves in their own terminal."


def _tokens(cmd):
    s = cmd
    for a, b in (("$(", " ; "), ("`", " ; "), ("<(", " ; "), (">(", " ; "), ("\r", " "), ("\n", " ; ")):
        s = s.replace(a, b)
    s = re.sub(r"(\d*>>?|<)", r" \1 ", s)
    try:
        lex = shlex.shlex(s, posix=True, punctuation_chars=";&|()")
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:
        out = []
        for t in re.split(r"\s+|([;&|()]+)", s):
            if t:
                out.append(t.strip("'\""))
        return out


def segments(cmd):
    """Split a shell command into (separator_before, [tokens]) segments."""
    segs, cur, prev = [], [], ""
    for t in _tokens(cmd):
        if t and all(c in PUNCT for c in t):
            if cur:
                segs.append((prev, cur))
                cur = []
            prev = t
        else:
            cur.append(t)
    if cur:
        segs.append((prev, cur))
    return segs


def _base(tok):
    return os.path.basename(tok.lstrip("\\").rstrip("/")).lower()


def command_word(toks):
    """Index and basename of the real command, skipping assignments and wrappers. (None, None) when there is none."""
    i = 0
    while i < len(toks):
        t = toks[i]
        b = _base(t)
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            i += 1
            continue
        if b in WRAPPERS:
            i += 1
            while i < len(toks) and (toks[i].startswith("-") or re.match(r"^[0-9.]+[smhd]?$", toks[i])
                                     or (b == "env" and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]))):
                i += 1
            continue
        return i, b
    return None, None


def _secret_path(tok):
    t = tok.strip("'\"")
    if not t or re.search(r"\s", t):
        return False
    parts = [t]
    if "=" in t:
        parts.append(t.split("=", 1)[1])
    for p in parts:
        p = p.replace("\\", "/")
        if SECRET_DIR.search(p.replace("~", "/home/x", 1)):
            return True
        b = os.path.basename(p.rstrip("/"))
        if not b:
            continue
        if SECRET_OK.match(b):
            continue
        if SECRET_BASE.match(b):
            return True
        if any(c in b for c in "*?[") and b.startswith("."):
            for name in (".env", ".env.local", ".env.production", ".npmrc", ".netrc", ".git-credentials"):
                if fnmatch.fnmatchcase(name, b):
                    return True
    return False


def _git(a):
    i = 0
    while i < len(a):
        t = a[i]
        if t in ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"):
            if t == "-c" and i + 1 < len(a) and re.match(r"(?i)(core\.(hookspath|fsmonitor|sshcommand|editor|pager)|alias\.)", a[i + 1]):
                return "overriding git hooks or commands through -c"
            i += 2
            continue
        if t.startswith("-"):
            i += 1
            continue
        break
    if i >= len(a):
        return None
    sub, r = a[i].lower(), a[i + 1:]
    shorts = [x[1:] for x in r if re.match(r"^-[A-Za-z]+$", x)]
    if any(x in ("--no-verify", "--no-gpg-sign") for x in r):
        return "bypassing git hooks or signing"
    if sub == "commit":
        for s in shorts:
            cut = min([s.index(c) for c in "mFCct" if c in s] or [len(s)])
            if "n" in s[:cut]:
                return "bypassing git hooks (commit -n)"
    if sub == "push":
        if any(x.startswith(("--force", "--mirror", "--delete", "--prune")) for x in r) or any(("f" in s or "d" in s) for s in shorts):
            return "force push or remote delete"
        for x in r:
            if not x.startswith("-") and (x.startswith("+") or x.startswith(":")):
                return "force push or remote delete (refspec)"
    if sub == "reset" and "--hard" in r:
        return "git reset --hard (destroys uncommitted work)"
    if sub == "clean" and (any("f" in s for s in shorts) or "--force" in r) and not (any("n" in s for s in shorts) or "--dry-run" in r):
        return "git clean (deletes untracked files)"
    if sub in ("checkout", "restore"):
        if any(x in (".", "*", ":/", "./") for x in r) or (sub == "checkout" and (any("f" in s for s in shorts) or "--force" in r)):
            return "discarding all uncommitted changes"
    if sub == "branch" and any("D" in s for s in shorts):
        return "force deleting a branch"
    if sub == "stash" and r[:1] == ["clear"]:
        return "git stash clear (loses stashed work)"
    if sub in ("filter-branch", "filter-repo"):
        return "rewriting git history"
    if sub == "update-ref" and ("-d" in r or "--delete" in r):
        return "deleting a git ref"
    if sub == "reflog" and r[:1] and r[0] in ("expire", "delete"):
        return "destroying the git reflog"
    if sub == "gc" and any(x.startswith("--prune") for x in r):
        return "pruning git objects"
    if sub == "config" and any(x in ("--global", "--system") for x in r):
        return "changing global git config"
    return None


def _rm(a):
    rec, targets, end = False, [], False
    for t in a:
        if not end and t == "--":
            end = True
        elif not end and t.startswith("--"):
            rec = rec or t == "--recursive"
        elif not end and t.startswith("-") and len(t) > 1:
            rec = rec or "r" in t or "R" in t
        else:
            targets.append(t)
    if not rec:
        return None
    if not targets:
        return "recursive delete without a clear target"
    for t in targets:
        if ".." in t or t.startswith(("/", "~", "-")) or any(c in t for c in "$*?[{") or not SAFE_RM.match(t):
            return "recursive delete outside known build folders (%s)" % t
    return None


def check_bash(cmd, depth=0):
    """Return a reason string when the command must be blocked, else None."""
    if not isinstance(cmd, str) or not cmd.strip():
        return "empty or unreadable command"
    if depth > 4:
        return "deeply nested shell command"
    if AGENT_SWITCH.search(cmd):
        return "starting an agent with permission checks or the sandbox disabled"
    if PIPE_DL.search(cmd):
        return "running a download directly in a shell or interpreter"
    if FORKBOMB.search(cmd):
        return "fork bomb"
    if SECRET_ENV.search(cmd):
        return "reading a secret environment variable"
    if re.search(r"/proc/[^/\s]+/environ", cmd):
        return "dumping a process environment"
    segs = segments(cmd)
    for n, (sep, toks) in enumerate(segs):
        i, c = command_word(toks)
        raw0 = _base(toks[0]) if toks else ""
        if raw0 in PRIV or c in PRIV:
            return "privilege escalation (%s)" % (c or raw0)
        if c is None:
            if raw0 == "env":
                return "dumping the environment"
            continue
        a = toks[i + 1:]
        low = [x.lower() for x in a]
        text = " ".join(toks)
        if c.endswith((".exe", ".bat", ".cmd", ".ps1", ".msi")) or c in WIN or re.match(r"^/mnt/[a-z]/", toks[i], re.I):
            return "starting a Windows program from WSL (it runs outside the sandbox)"
        if c in ("printenv",) or (c == "export" and "-p" in a) or (c in ("declare", "typeset") and any(re.match(r"^-[a-z]*[xp]", x) for x in a)) \
                or (c == "set" and not a) or (c == "env" and not a):
            return "dumping the environment"
        if c == "rm":
            r = _rm(a)
            if r:
                return r
        if c == "find" and ("-delete" in a or any(x in ("-exec", "-execdir", "-ok") and _base(a[k + 1]) in ("rm", "shred", "unlink", "mv", "sh", "bash")
                                                 for k, x in enumerate(a[:-1]))):
            return "bulk delete or exec through find"
        if c == "git":
            r = _git(a)
            if r:
                return r
        if c == "gh" and len(low) >= 2 and ((low[0], low[1]) in GH_DENY or low[0] == "secret"):
            return "publishing, deleting or reading credentials through gh"
        if c in DISK or c.startswith("mkfs"):
            return "disk or power command (%s)" % c
        if c == "dd" and any(x.lower().startswith("of=/dev/") for x in a):
            return "raw write to a device"
        if c == "chmod" and any(re.match(r"^(0?777|a[+=]rwx|o[+=]w|a[+=]w|ugo[+=]rwx)$", x) for x in a):
            return "world-writable permissions"
        if c == "crontab" and "-l" not in a:
            return "changing scheduled jobs"
        if c == "vercel" and (not low or "--prod" in low):
            return "publishing or deploying (vercel)"
        if c in PUBLISH and low and (low[0] in PUBLISH[c] or "*" in PUBLISH[c]):
            return "publishing or deploying (%s %s)" % (c, low[0])
        if c == "dotnet" and low[:2] == ["nuget", "push"]:
            return "publishing a package"
        if c in FLASH or (c == "adb" and low and low[0] in ("install", "push", "reboot", "shell", "uninstall", "sideload", "root", "remount")):
            return "flashing or writing to a device"
        if any(re.match(r"^/dev/(tty[A-Za-z]|serial/|cu\.)", x) for x in toks):
            return "talking to a serial device (machine or controller)"
        if (c in DB_CLIENTS or any(_base(x) in DB_CLIENTS for x in a[:2])) and DB_BAD.search(text):
            return "destructive database command"
        if sep in ("|", "|&") and c in INTERP and n > 0:
            _, pc = command_word(segs[n - 1][1])
            if pc in DOWNLOADERS:
                return "piping a download into a shell or interpreter"
        if c in SHELLS and "-c" in a and a.index("-c") + 1 < len(a):
            r = check_bash(a[a.index("-c") + 1], depth + 1)
            if r:
                return r
        if c == "eval" and a:
            r = check_bash(" ".join(a), depth + 1)
            if r:
                return r
        for t in toks:
            if _secret_path(t):
                return "touching a secret or credential file (%s)" % os.path.basename(t.rstrip("/"))
        if GUARDED.search(" " + text):
            writes = any(re.match(r"^\d*>>?$", x) for x in toks) or c not in READERS \
                or (c == "git" and low and low[0] in ("checkout", "restore", "apply", "rm", "mv", "clean", "stash", "reset")) \
                or (c == "find" and any(x.startswith("-exec") or x == "-delete" for x in a)) \
                or (c in ("python", "python3") and "-c" in a)
            if writes:
                return "changing the guardrails (.claude/hooks, .claude/settings, .ees, .git/hooks, harness hook and permission files)"
    return None


def check_file(tool, raw, cwd, proj, home):
    """Return a reason string when the file tool call must be blocked, else None."""
    if not isinstance(raw, str) or not raw.strip():
        return "empty or unreadable file path"
    p = raw.replace("\\", "/")
    if p.startswith("~"):
        p = home.rstrip("/") + p[1:]
    if not os.path.isabs(p):
        p = os.path.join(cwd or proj or ".", p)
    cands = {os.path.normpath(p)}
    try:
        cands.add(os.path.realpath(p))
    except OSError:
        pass
    proj_r = os.path.realpath(proj) if proj else ""
    write = tool in ("Edit", "Write", "NotebookEdit", "MultiEdit")
    for c in cands:
        b = os.path.basename(c)
        if SECRET_DIR.search(c) or (SECRET_BASE.match(b) and not SECRET_OK.match(b)):
            return "%s looks like secret material" % b
        if home and c in (os.path.join(home, ".claude.json"), os.path.join(home, ".claude", ".credentials.json")):
            return "agent credentials"
        if not write:
            continue
        rel = None
        for root in {proj, proj_r} - {""}:
            if c == root or c.startswith(root.rstrip("/") + "/"):
                rel = os.path.relpath(c, root)
        if rel is not None:
            if rel == ".git" or rel.startswith(".git/"):
                return "git internals"
            if rel.startswith(".claude/hooks") or rel in (".claude/settings.json", ".claude/settings.local.json"):
                return "guardrail hooks and settings"
            if rel in (".codex/hooks.json", ".gemini/settings.json", ".cursor/hooks.json", "opencode.json", "opencode.jsonc") \
                    or rel.startswith(".github/hooks/"):
                return "guardrail hooks and settings of another harness"
            if rel == ".ees" or rel.startswith(".ees/"):
                return "kit manifest and backups"
            if re.match(r"^cases/[^/]+/original(/|$)", rel):
                return "original reverse-engineering target (work on a copy in cases/<id>/work/)"
        elif home:
            h = home.rstrip("/") + "/"
            if c.startswith(h):
                hr = c[len(h):]
                if hr.startswith(".claude/") and not re.match(r"^\.claude/(projects/[^/]+/memory|plans)(/|$)", hr):
                    return "user-level agent configuration"
                if hr in (".bashrc", ".bash_profile", ".bash_aliases", ".profile", ".zshrc", ".zprofile", ".gitconfig") \
                        or hr.startswith((".config/git/", ".ees/", ".local/bin/")):
                    return "shell, git or kit configuration in the home directory"
            elif c.startswith(("/etc/", "/usr/", "/bin/", "/sbin/", "/boot/", "/lib/", "/lib64/", "/opt/", "/var/")) \
                    and not c.startswith(("/var/tmp/", "/var/folders/")):
                return "system path"
    return None


def _read_input():
    data = json.loads(sys.stdin.read() or "")
    if not isinstance(data, dict):
        raise ValueError("hook input is not an object")
    return data


def _block(reason):
    sys.stderr.write(MSG % reason + "\n")
    sys.exit(2)


def _norm(d):
    """Hook input differs per harness. Return (tool name, tool input dict or None, cwd or None).

    Claude Code, Codex, Gemini CLI: tool_name + tool_input. Copilot CLI: toolName + toolArgs (a JSON string).
    Cursor native hooks: the fields sit at the top level (command, file_path, cwd, workspace_roots).
    """
    name = d.get("tool_name") or d.get("toolName") or d.get("tool") or d.get("hook_event_name") or d.get("hookEventName") or ""
    ti = None
    for key in ("tool_input", "toolInput", "toolArgs"):
        if key in d:
            ti = d[key]
            break
    else:
        if any(k in d for k in ("command", "cmd") + FILE_KEYS):
            ti = d
    if isinstance(ti, str):
        try:
            ti = json.loads(ti)
        except ValueError:
            ti = None
    if not isinstance(ti, dict):
        ti = None
    roots = d.get("workspace_roots")
    cwd = d.get("cwd") or (roots[0] if isinstance(roots, list) and roots and isinstance(roots[0], str) else None)
    return str(name), ti, cwd if isinstance(cwd, str) else None


def _command(ti):
    """The shell command of a tool call as one string, or None. Codex sends an argv list."""
    for k in ("command", "cmd", "script"):
        v = ti.get(k)
        if isinstance(v, str):
            return v
        if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
            if len(v) >= 3 and _base(v[0]) in SHELLS and v[1] in ("-c", "-lc", "-ic", "-lic"):
                return v[2]
            return " ".join(shlex.quote(x) for x in v)
    return None


def _paths(ti):
    """Every file path named by a tool call, including the files inside an apply_patch body."""
    out = []
    for k in FILE_KEYS:
        v = ti.get(k)
        if isinstance(v, str) and v.strip():
            out.append(v[7:] if v.startswith("file://") else v)
    for k in LIST_KEYS:
        v = ti.get(k)
        if isinstance(v, list):
            out += [x for x in v if isinstance(x, str) and x.strip()]
    for v in ti.values():
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, str) and "*** Begin Patch" in x:
                out += [a or b for a, b in PATCH_FILE.findall(x)]
    seen, uniq = set(), []
    for p in out:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def _proj(cwd=None):
    """Project root: the harness variable, else the folder that holds this hook, else the working directory."""
    for k in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR"):
        if os.environ.get(k):
            return os.environ[k]
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here) == "hooks" and os.path.basename(os.path.dirname(here)) == ".claude":
        return os.path.dirname(os.path.dirname(here))
    return cwd or os.getcwd()


def _do_bash(ti):
    r = check_bash(_command(ti))
    if r:
        _block(r)


def _do_files(name, ti, cwd):
    proj = _proj(cwd)
    tool = name if name in CLAUDE_FILE_TOOLS else ("Read" if READ_TOOLS.match(name) else "Write")
    for path in (_paths(ti) or [None]):
        r = check_file(tool, path, cwd or proj, proj, os.path.expanduser("~"))
        if r:
            _block(r)


def mode_bash():
    name, ti, _ = _norm(_read_input())
    if ti is None:
        _block("hook input has no tool_input")
    _do_bash(ti)
    sys.exit(0)


def mode_files():
    name, ti, cwd = _norm(_read_input())
    if ti is None:
        _block("hook input has no tool_input")
    _do_files(name or "Write", ti, cwd)
    sys.exit(0)


def mode_auto():
    name, ti, cwd = _norm(_read_input())
    shell, filetool = bool(SHELL_TOOLS.match(name)), bool(FILE_TOOLS.match(name))
    if ti is None:
        if shell or filetool or not name:
            _block("hook input has no tool input")
        sys.exit(0)
    has_cmd, paths = _command(ti) is not None, _paths(ti)
    if shell or (has_cmd and not paths and not filetool):
        _do_bash(ti)
    elif filetool or paths:
        _do_files(name, ti, cwd)
    sys.exit(0)


def mode_format():
    try:
        d = _read_input()
        f = (d.get("tool_input") or {}).get("file_path") or ""
        if not f or not os.path.isfile(f):
            return
        proj = _proj(d.get("cwd"))
        ext = os.path.splitext(f)[1].lower()
        cmd = None
        prettier = os.path.join(proj, "node_modules", ".bin", "prettier")
        if ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".css", ".scss", ".html", ".vue", ".svelte", ".json", ".md", ".yml", ".yaml"):
            if os.path.isfile(prettier):
                cmd = [prettier, "--write", "--log-level", "warn", f]
        elif ext == ".py":
            cmd = ["ruff", "format", "-q", f]
        elif ext == ".rs":
            cmd = ["rustfmt", "-q", f]
        elif ext == ".go":
            cmd = ["gofmt", "-w", f]
        if cmd:
            subprocess.run(cmd, cwd=proj, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False)
    except Exception:
        pass


def _guard_status(proj):
    """Return (ok, [problems]) for the project guardrails. Used by the session hook and by `ees doctor`."""
    bad = []
    hooks = os.path.join(proj, ".claude", "hooks")
    for f in ("guard.sh", "ees_guard.py"):
        if not os.path.isfile(os.path.join(hooks, f)):
            bad.append("missing hook file .claude/hooks/%s" % f)
    for name in ("settings.json", "settings.local.json"):
        path = os.path.join(proj, ".claude", name)
        if not os.path.isfile(path):
            if name == "settings.json":
                bad.append("missing .claude/settings.json")
            continue
        try:
            s = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            bad.append(".claude/%s is not valid JSON (%s)" % (name, e))
            continue
        sb = s.get("sandbox") or {}
        pm = s.get("permissions") or {}
        if name == "settings.json":
            if sb.get("enabled") is not True:
                bad.append("sandbox.enabled is not true")
            if sb.get("failIfUnavailable") is not True:
                bad.append("sandbox.failIfUnavailable is not true")
            if pm.get("disableBypassPermissionsMode") != "disable":
                bad.append("bypassPermissions mode is not disabled")
            cmds = json.dumps(s.get("hooks") or {})
            for m in ("guard.sh bash", "guard.sh files"):
                if m not in cmds:
                    bad.append("hook not wired: %s" % m)
        else:
            if sb.get("enabled") is False:
                bad.append("settings.local.json turns the sandbox off")
        if sb.get("allowUnsandboxedCommands") is True:
            bad.append("%s allows unsandboxed commands" % name)
        if pm.get("defaultMode") == "bypassPermissions":
            bad.append("%s sets bypassPermissions" % name)
    return (not bad), bad


def mode_session():
    try:
        try:
            d = _read_input()
        except Exception:
            d = {}
        proj = _proj(d.get("cwd"))
        ver = "?"
        try:
            ver = json.load(open(os.path.join(proj, ".ees", "manifest.json"), encoding="utf-8")).get("kit_version", "?")
        except Exception:
            pass
        ok, bad = _guard_status(proj)
        out = ["EES Fable MAX %s. Tracks: build G0-G8, reverse engineering R0-R8, craft C0-C5. "
               "Status words: PASS, FAIL, NOT_RUN, each with an evidence path." % ver]
        out.append("Guardrails: OK (hooks, sandbox, bypass off)." if ok else
                   "GUARDRAIL WARNING, tell the user before doing anything else: " + "; ".join(bad))
        state = os.path.join(proj, "docs", "STATE.md")
        if os.path.isfile(state):
            txt = open(state, encoding="utf-8", errors="replace").read()
            m = re.search(r"(?ms)^## Now\s*\n(.*?)(?=^## |\Z)", txt)
            now = (m.group(1) if m else txt).strip()
            if now:
                out.append("Project memory, docs/STATE.md (Now):\n" + now[:1200])
        hand = os.path.join(proj, "docs", "handoffs")
        if os.path.isdir(hand):
            hs = sorted(f for f in os.listdir(hand) if f.endswith(".md") and f != "TEMPLATE.md")
            if hs:
                out.append("Latest handoff: docs/handoffs/%s (read it before continuing old work)." % hs[-1])
        if d.get("source") == "compact":
            out.append("Context was compacted: re-read docs/STATE.md and the active tasks.md before continuing.")
        print("\n".join(out))
    except Exception:
        pass


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode in ("bash", "files", "auto"):
        try:
            {"bash": mode_bash, "files": mode_files, "auto": mode_auto}[mode]()
        except SystemExit:
            raise
        except Exception as e:
            _block("the guard could not read this call (%s: %s)" % (type(e).__name__, e))
    elif mode == "format":
        mode_format()
    elif mode == "session":
        mode_session()
    sys.exit(0)


if __name__ == "__main__":
    main()
