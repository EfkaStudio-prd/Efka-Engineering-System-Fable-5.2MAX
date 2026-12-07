"""EES adapters for coding-agent harnesses: ees harness list|status|add|remove|sync.

The kit lives in .claude/ (skills, hooks, settings) plus AGENTS.md. Claude Code, Cursor, GitHub Copilot CLI
and OpenCode read .claude/skills themselves. Codex CLI and Gemini CLI read .agents/skills, so `add` copies
the skills there with a frontmatter reduced to name and description. Guard wiring differs per harness and
is reported as it is: hook (a pre-tool hook runs the guard), rules (static deny rules, no hook) or none.

Generated hook commands walk upward from $PWD until they find .claude/hooks/guard.sh. They do not depend on
CLAUDE_PROJECT_DIR or GEMINI_PROJECT_DIR, they work from a sub-folder, and they end with `|| exit 2`, so a
missing or broken guard blocks the call (fail closed) instead of letting it through.

Everything `add` writes is recorded in .ees/harness.json; `remove` takes exactly that back.
What was tested with the real programs and what was not is listed in docs/HARNESSES.md.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys

IDS = ("claude", "cursor", "copilot", "opencode", "codex", "gemini", "agents")
SHARED = ("codex", "gemini", "agents")
GUARD = ".claude/hooks/guard.sh"
MANIFEST = ".ees/harness.json"
SKILL_ROOT = ".agents/skills"

INFO = {
    "claude": ("Claude Code", ".claude/skills", "CLAUDE.md", "hook",
               "nothing: this is the base the kit installs"),
    "cursor": ("Cursor (IDE and agent CLI)", ".claude/skills", "AGENTS.md", "hook",
               ".cursor/hooks.json (beforeShellExecution); Cursor also runs the Claude hooks in .claude/settings.json"),
    "copilot": ("GitHub Copilot CLI", ".claude/skills", "AGENTS.md", "hook",
                ".github/hooks/ees-guard.json (preToolUse); Copilot also runs the Claude hooks in .claude/settings.json"),
    "opencode": ("OpenCode", ".claude/skills", "AGENTS.md", "rules",
                 "deny rules in opencode.jsonc (OpenCode has no pre-tool hook, so this is a rule list, not the guard)"),
    "codex": ("Codex CLI", SKILL_ROOT, "AGENTS.md", "hook",
              ".agents/skills copies and .codex/hooks.json (trust the hooks once with /hooks inside Codex)"),
    "gemini": ("Gemini CLI", SKILL_ROOT, "AGENTS.md", "hook",
               ".agents/skills copies, hooks and context.fileName in .gemini/settings.json"),
    "agents": ("Any other Agent Skills host", SKILL_ROOT, "AGENTS.md", "none",
               ".agents/skills copies only; no guard is wired, so use the sandbox or approval mode of that tool"),
}


def hook_command():
    return ('d="$PWD"; while [ "$d" != "/" ] && [ ! -f "$d/%s" ]; do d="$(dirname "$d")"; done; '
            '[ -f "$d/%s" ] && bash "$d/%s" auto || exit 2' % (GUARD, GUARD, GUARD))


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def _json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _path(project, rel):
    if os.path.isabs(rel) or rel == ".." or rel.startswith("../"):
        raise ValueError("refusing a path outside the project: %s" % rel)
    out = os.path.abspath(os.path.join(project, rel))
    if os.path.commonpath((project, out)) != project:
        raise ValueError("refusing a path outside the project: %s" % rel)
    return out


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".ees-tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _delete(project, path):
    """Remove a file, then every folder above it that became empty (never the project itself)."""
    os.remove(path)
    d = os.path.dirname(path)
    while d != project and d.startswith(project + os.sep):
        try:
            os.rmdir(d)
        except OSError:
            break
        d = os.path.dirname(d)


# ---------------------------------------------------------------- skills for .agents/skills

def _frontmatter(text):
    if not text.startswith("---\n"):
        raise ValueError("skill has no frontmatter")
    end = text.find("\n---", 4)
    if end < 0:
        raise ValueError("skill frontmatter is not closed")
    vals = {}
    for line in text[4:end].splitlines():
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        vals[key.strip()] = value
    body = text[end + 4:]
    if body.startswith("\n"):
        body = body[1:]
    if not vals.get("name") or not vals.get("description"):
        raise ValueError("skill frontmatter needs name and description")
    return vals, body


def _yaml_str(value):
    """A plain YAML scalar when that is safe, else a JSON string (valid as a double-quoted YAML scalar)."""
    plain = (re.match(r"^[A-Za-z0-9(][^\n]*$", value) and ": " not in value and " #" not in value
             and not value.endswith(":"))
    return value if plain else json.dumps(value, ensure_ascii=False)


def skill_copy(text):
    """SKILL.md for .agents/skills: name and description only, Claude-only fields turned into plain notes."""
    vals, body = _frontmatter(text)
    lines = ["---", "name: " + vals["name"], "description: " + _yaml_str(vals["description"]), "---"]
    if vals.get("disable-model-invocation", "").lower() == "true":
        lines.append("Human gate: run this skill only when the user asks for it by name.\n")
    if vals.get("context", "") == "fork" or "agent" in vals:
        lines.append("Run this in a separate sub-agent or sub-task when the tool has one; "
                     "otherwise do it inline and keep the result short.\n")
    lines.append(body.replace("$ARGUMENTS", "the user's request"))
    out = "\n".join(lines)
    return (out if out.endswith("\n") else out + "\n").encode("utf-8")


def _skills(project):
    base = _path(project, ".claude/skills")
    if not os.path.isdir(base):
        return None
    return [(n, os.path.join(base, n)) for n in sorted(os.listdir(base))
            if os.path.isfile(os.path.join(base, n, "SKILL.md"))]


def _skill_writes(project, skills):
    """(rel, bytes) for every file that must be created. Raises before anything is written on a conflict."""
    out = []
    for name, src in skills:
        text = _read_bytes(os.path.join(src, "SKILL.md")).decode("utf-8")
        wanted = {"SKILL.md": skill_copy(text)}
        if _frontmatter(text)[0].get("disable-model-invocation", "").lower() == "true":
            wanted["agents/openai.yaml"] = b"policy:\n  allow_implicit_invocation: false\n"
        for root, _, files in os.walk(src):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, src).replace(os.sep, "/")
                if rel != "SKILL.md":
                    wanted[rel] = _read_bytes(full)
        for rel, data in sorted(wanted.items()):
            target_rel = "%s/%s/%s" % (SKILL_ROOT, name, rel)
            target = _path(project, target_rel)
            if os.path.exists(target):
                if not os.path.isfile(target) or _read_bytes(target) != data:
                    raise ValueError("%s exists and differs from the kit skill; move it away first" % target_rel)
                continue
            out.append((target_rel, data))
    return out


# ---------------------------------------------------------------- JSON config merges

def _strip_jsonc(text):
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        else:
            out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def _merges(project, hid):
    """[(rel, defaults, [(json_path, entries)])] for one harness."""
    cmd = hook_command()
    if hid == "cursor":
        return [(".cursor/hooks.json", {"version": 1}, [(["hooks", "beforeShellExecution"], [{"command": cmd}])])]
    if hid == "copilot":
        entry = {"type": "command", "bash": cmd, "timeoutSec": 30}
        return [(".github/hooks/ees-guard.json", {"version": 1}, [(["hooks", "preToolUse"], [entry])])]
    if hid == "codex":
        groups = [{"matcher": m, "hooks": [{"type": "command", "command": cmd}]}
                  for m in ("Bash", "apply_patch", "Edit|Write")]
        return [(".codex/hooks.json", {}, [(["hooks", "PreToolUse"], groups)])]
    if hid == "gemini":
        def group(matcher, name):
            return {"matcher": matcher, "hooks": [{"name": name, "type": "command", "command": cmd, "timeout": 30000}]}
        groups = [group("run_shell_command", "ees-guard-shell"),
                  group("read_file|read_many_files|write_file|replace", "ees-guard-files")]
        names = ["AGENTS.md"]
        try:
            cur = json.loads(_read_bytes(_path(project, ".gemini/settings.json")).decode("utf-8"))
        except (OSError, ValueError):
            cur = {}
        if not (isinstance(cur, dict) and isinstance(cur.get("context"), dict) and cur["context"].get("fileName")):
            names.append("GEMINI.md")
        return [(".gemini/settings.json", {}, [(["hooks", "BeforeTool"], groups), (["context", "fileName"], names)])]
    if hid == "opencode":
        rel = "opencode.json" if os.path.isfile(_path(project, "opencode.json")) else "opencode.jsonc"
        shell = ("rm -rf *", "sudo *", "git push --force*", "git push -f*", "git reset --hard*", "git clean *",
                 "shutdown*", "reboot*", "poweroff*", "mkfs*", "dd *", "curl * | *sh*", "wget * | *sh*",
                 "chmod -R 777 *", "npm publish*", "git config --global *")
        rules = [{"action": "shell", "resource": p, "effect": "deny"} for p in shell]
        for p in ("*.env", "*.pem", "*id_rsa", "*id_ed25519"):
            rules.append({"action": "read", "resource": p, "effect": "deny"})
        for p in ("*.claude/hooks/*", "*.claude/settings.json", "*.codex/hooks.json", "*.gemini/settings.json",
                  "*.cursor/hooks.json", "*.github/hooks/*", "*opencode.json", "*opencode.jsonc", "*.ees/*"):
            rules.append({"action": "edit", "resource": p, "effect": "deny"})
        return [(rel, {}, [(["permissions"], rules)])]
    return []


def _merge_json(project, rel, defaults, additions, dry, notes):
    path = _path(project, rel)
    existed = os.path.exists(path)
    raw = _read_bytes(path) if existed else b""
    obj = {}
    if existed:
        try:
            obj = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            try:
                json.loads(_strip_jsonc(raw.decode("utf-8")))
            except (ValueError, UnicodeDecodeError):
                raise ValueError("%s is not valid JSON; nothing was changed" % rel)
            side = ".ees/%s.ees-rules.json" % os.path.basename(rel)
            data = {}
            for keypath, entries in additions:
                cur = data
                for key in keypath[:-1]:
                    cur = cur.setdefault(key, {})
                cur[keypath[-1]] = entries
            notes.append("%s has comments, so it was left as it is. Merge %s into it by hand." % (rel, side))
            target = _path(project, side)
            if os.path.exists(target):
                return None
            if not dry:
                _write(target, _json_bytes(data))
            return {"path": side, "created": True, "sha256": _sha_bytes(_json_bytes(data))}
    if not isinstance(obj, dict):
        raise ValueError("%s must contain a JSON object" % rel)
    changed = []
    for key, value in defaults.items():
        if key not in obj:
            obj[key] = value
            changed.append({"json_path": [key], "set": value})
    for keypath, entries in additions:
        cur = obj
        for key in keypath[:-1]:
            if cur.get(key) is None:
                cur[key] = {}
            cur = cur[key]
            if not isinstance(cur, dict):
                raise ValueError("%s: %s is not an object" % (rel, key))
        key = keypath[-1]
        arr = cur.get(key)
        if arr is None:
            arr = cur[key] = []
        elif isinstance(arr, str):
            arr = cur[key] = [arr]
        if not isinstance(arr, list):
            raise ValueError("%s: %s is not a list" % (rel, ".".join(keypath)))
        for item in entries:
            if item not in arr:
                arr.append(item)
                changed.append({"json_path": list(keypath), "entry": item})
    if not changed:
        return None
    data = _json_bytes(obj)
    if not dry:
        _write(path, data)
    entry = {"path": rel, "created": not existed, "sha256": _sha_bytes(data), "merged": changed}
    if existed:
        entry["before_b64"] = base64.b64encode(raw).decode("ascii")
    return entry


def _unmerge(obj, items):
    """Take our entries out of a parsed config again and drop containers that became empty."""
    for item in items:
        keys = item["json_path"]
        chain, cur = [], obj
        for key in keys[:-1]:
            if not isinstance(cur, dict) or key not in cur:
                cur = None
                break
            chain.append((cur, key))
            cur = cur[key]
        if not isinstance(cur, dict) or keys[-1] not in cur:
            continue
        last = keys[-1]
        if "set" in item:
            if cur[last] == item["set"]:
                del cur[last]
        elif isinstance(cur[last], list):
            cur[last] = [x for x in cur[last] if x != item["entry"]]
            if not cur[last]:
                del cur[last]
        for parent, key in reversed(chain):
            if parent.get(key) == {}:
                del parent[key]


# ---------------------------------------------------------------- manifest, add, remove

def _load_manifest(project):
    path = _path(project, MANIFEST)
    if not os.path.exists(path):
        return {"version": 2, "harnesses": {}}
    try:
        obj = json.loads(_read_bytes(path).decode("utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError("%s is not valid JSON (%s)" % (MANIFEST, e))
    if not isinstance(obj, dict) or not isinstance(obj.setdefault("harnesses", {}), dict):
        raise ValueError("%s has an unexpected shape" % MANIFEST)
    return obj


def _save_manifest(project, manifest):
    path = _path(project, MANIFEST)
    if manifest["harnesses"] or manifest.get("agents_skills"):
        _write(path, _json_bytes(manifest))
    elif os.path.isfile(path):
        _delete(project, path)


def _add(project, hid, manifest, dry):
    out = {"id": hid, "written": [], "merged": [], "notes": []}
    if hid == "claude":
        out["notes"].append("Claude Code is the base; nothing to add.")
        return out
    if hid in manifest["harnesses"]:
        out["notes"].append("%s is already added. Run `ees harness sync` after `ees update` to refresh it." % hid)
        return out
    skills = _skills(project)
    if skills is None:
        raise ValueError('no .claude/skills here; run "ees init" in the project first')
    rec = {"files": []}
    writes = _skill_writes(project, skills) if hid in SHARED and manifest.get("agents_skills") is None else []
    for rel, defaults, additions in _merges(project, hid):
        _merge_json(project, rel, defaults, additions, True, [])
    if hid in SHARED:
        shared = manifest.get("agents_skills")
        if shared is None:
            files = []
            for rel, data in writes:
                if not dry:
                    _write(_path(project, rel), data)
                files.append({"path": rel, "sha256": _sha_bytes(data)})
                out["written"].append(rel)
            shared = {"files": files, "users": []}
            if not dry:
                manifest["agents_skills"] = shared
        if not dry and hid not in shared["users"]:
            shared["users"].append(hid)
    for rel, defaults, additions in _merges(project, hid):
        entry = _merge_json(project, rel, defaults, additions, dry, out["notes"])
        if entry:
            rec["files"].append(entry)
            out["merged" if entry.get("merged") else "written"].append(entry["path"])
    if hid == "codex":
        out["notes"].append("Open Codex in this project and trust the new hooks once with /hooks.")
    if hid == "agents":
        out["notes"].append("No guard is wired for this target. Use the tool's own sandbox or approval mode.")
    if hid == "opencode":
        out["notes"].append("OpenCode gets deny rules, not the guard hook. Keep its approval prompts on.")
    if not dry:
        manifest["harnesses"][hid] = rec
    return out


def _remove(project, hid, manifest, dry):
    out = {"id": hid, "removed": [], "kept": [], "notes": []}
    rec = manifest["harnesses"].get(hid)
    if rec is None:
        out["notes"].append("%s is not recorded for this project." % hid)
        return out
    for f in rec.get("files", []):
        path = _path(project, f["path"])
        if not os.path.isfile(path):
            continue
        raw = _read_bytes(path)
        same = _sha_bytes(raw) == f.get("sha256")
        if same and f.get("created"):
            if not dry:
                _delete(project, path)
            out["removed"].append(f["path"])
        elif same and f.get("before_b64"):
            if not dry:
                _write(path, base64.b64decode(f["before_b64"]))
            out["removed"].append(f["path"] + " (restored)")
        elif f.get("merged"):
            try:
                obj = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                out["kept"].append(f["path"] + " (changed and no longer plain JSON; remove the EES entries by hand)")
                continue
            _unmerge(obj, f["merged"])
            if not dry:
                if obj == {} and f.get("created"):
                    _delete(project, path)
                else:
                    _write(path, _json_bytes(obj))
            out["removed"].append(f["path"] + " (EES entries only; your later changes stay)")
        else:
            out["kept"].append(f["path"] + " (changed since it was added)")
    shared = manifest.get("agents_skills")
    if hid in SHARED and shared is not None:
        users = [u for u in shared.get("users", []) if u != hid]
        if users:
            out["notes"].append("%s stays because it is still used by: %s" % (SKILL_ROOT, ", ".join(users)))
            if not dry:
                shared["users"] = users
        else:
            for f in shared.get("files", []):
                path = _path(project, f["path"])
                if not os.path.isfile(path):
                    continue
                if _sha_bytes(_read_bytes(path)) == f.get("sha256"):
                    if not dry:
                        _delete(project, path)
                    out["removed"].append(f["path"])
                else:
                    out["kept"].append(f["path"] + " (changed since it was added; it is yours now)")
            if not dry:
                del manifest["agents_skills"]
    if not dry:
        del manifest["harnesses"][hid]
    return out


# ---------------------------------------------------------------- status

def _has(project, rel, needle):
    p = _path(project, rel)
    try:
        return os.path.isfile(p) and needle in _read_bytes(p).decode("utf-8", "replace")
    except OSError:
        return False


def _guard_state(project, hid):
    script = os.path.isfile(_path(project, GUARD))
    claude = script and _has(project, ".claude/settings.json", "guard.sh")
    if hid == "claude":
        return "hook" if claude else "none (run: ees doctor)"
    if hid in ("cursor", "copilot"):
        rel = ".cursor/hooks.json" if hid == "cursor" else ".github/hooks/ees-guard.json"
        if script and _has(project, rel, "guard.sh"):
            return "hook (own file and the Claude hooks)"
        return "hook (through the Claude hooks in .claude/settings.json)" if claude else "none"
    if hid == "codex":
        return "hook (trust it once with /hooks)" if script and _has(project, ".codex/hooks.json", "guard.sh") else "none (not added)"
    if hid == "gemini":
        return "hook" if script and _has(project, ".gemini/settings.json", "guard.sh") else "none (not added)"
    if hid == "opencode":
        on = any(_has(project, rel, '"deny"') for rel in ("opencode.jsonc", "opencode.json"))
        return "rules (deny list, no hook)" if on else "none (not added)"
    return "none (this target has no guard)"


def status(project):
    manifest = _load_manifest(project)
    rows = []
    for hid in IDS:
        name, folder, instr, _, _ = INFO[hid]
        p = _path(project, folder)
        count = (sum(1 for n in os.listdir(p) if os.path.isfile(os.path.join(p, n, "SKILL.md")))
                 if os.path.isdir(p) else 0)
        found = instr if os.path.isfile(_path(project, instr)) else None
        rows.append({"id": hid, "name": name, "added": hid == "claude" or hid in manifest["harnesses"],
                     "skills_folder": folder, "skill_count": count, "instruction_file": found,
                     "guard": _guard_state(project, hid)})
    return rows


# ---------------------------------------------------------------- command line

def _parser():
    ap = argparse.ArgumentParser(prog="ees harness", description="Make an EES project usable from other coding agents.")
    sub = ap.add_subparsers(dest="action")
    for action in ("list", "status", "add", "remove", "sync"):
        sp = sub.add_parser(action)
        if action == "add":
            sp.add_argument("id", choices=IDS + ("all",))
        if action == "remove":
            sp.add_argument("id", choices=IDS + ("all",))
        sp.add_argument("--project", default=".")
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--dry-run", action="store_true")
    return ap


def _print(result, as_json):
    if as_json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    for row in result.get("harnesses", []):
        if "guard" in row and "skill_count" in row:
            print("%-9s %-5s skills: %-2s in %-15s instructions: %-10s guard: %s" % (
                row["id"], "added" if row["added"] else "-", row["skill_count"], row["skills_folder"],
                row["instruction_file"] or "missing", row["guard"]))
        else:
            print("%-9s %s\n          skills from %s, instructions from %s, guard level: %s\n          add writes: %s" % (
                row["id"], row["name"], row["skills_folder"], row["instruction_file"], row["guard_level"], row["adds"]))
    for step in result.get("steps", []):
        verb = "would change" if result.get("dry_run") else "changed"
        if "written" in step:
            n = len(step["written"]) + len(step["merged"])
            print("%s: %s %d file(s)" % (step["id"], verb, n))
            for rel in step["merged"]:
                print("  merged into %s" % rel)
            if step["written"]:
                print("  wrote %d file(s), first: %s" % (len(step["written"]), step["written"][0]))
        else:
            print("%s: removed %d, kept %d" % (step["id"], len(step["removed"]), len(step["kept"])))
            for rel in step["kept"]:
                print("  kept %s" % rel)
        for note in step["notes"]:
            print("  note: %s" % note)


def main(argv, root=None):
    try:
        a = _parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 0)
    if not a.action:
        _parser().print_help(sys.stderr)
        return 2
    if a.action == "list":
        rows = [{"id": h, "name": INFO[h][0], "skills_folder": INFO[h][1], "instruction_file": INFO[h][2],
                 "guard_level": INFO[h][3], "adds": INFO[h][4]} for h in IDS]
        _print({"harnesses": rows}, a.json)
        return 0
    project = os.path.realpath(os.path.abspath(a.project))
    if not os.path.isdir(project):
        print("ees harness: project folder does not exist: %s" % a.project, file=sys.stderr)
        return 1
    try:
        if a.action == "status":
            _print({"project": project, "harnesses": status(project)}, a.json)
            return 0
        manifest = _load_manifest(project)
        steps = []

        def run(fn, hid):
            try:
                steps.append(fn(project, hid, manifest, a.dry_run))
            except ValueError as e:
                steps.append({"id": hid, "written": [], "merged": [], "kept": ["nothing changed for %s" % hid],
                              "notes": ["FAILED: %s" % e]})
            if not a.dry_run:
                _save_manifest(project, manifest)

        if a.action == "add":
            for hid in ([h for h in IDS if h not in ("claude", "agents")] if a.id == "all" else [a.id]):
                run(_add, hid)
        elif a.action == "remove":
            for hid in (list(manifest["harnesses"]) if a.id == "all" else [a.id]):
                run(_remove, hid)
        else:
            ids = list(manifest["harnesses"])
            for hid in ids:
                run(_remove, hid)
            if not a.dry_run:
                for hid in ids:
                    run(_add, hid)
        _print({"project": project, "dry_run": a.dry_run, "steps": steps}, a.json)
        return 1 if any(s.get("kept") for s in steps) else 0
    except (OSError, ValueError) as e:
        print("ees harness: %s" % e, file=sys.stderr)
        return 1
