"""The six teams of the kit: read teams/teams.json and render it. Python 3.8+, stdlib only."""
import json
import os


def load(root):
    """Return the parsed teams file, or a dict with an 'error' key."""
    path = os.path.join(root, "teams", "teams.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return {"teams": [], "error": "%s: %s" % (path, e)}
    if not isinstance(data, dict) or not isinstance(data.get("teams"), list):
        return {"teams": [], "error": "%s has no 'teams' list" % path}
    return data


def find(data, name):
    for t in data.get("teams", []):
        if t.get("id") == name:
            return t
    return None


def problems(data, skills, agents):
    """Consistency of the teams file against the skills and subagents that exist. Returns a list of strings."""
    out = []
    if data.get("error"):
        return [data["error"]]
    seen = set()
    for t in data["teams"]:
        tid = t.get("id") or "?"
        for key in ("id", "title", "scope", "start", "skills", "tools", "gates"):
            if not t.get(key):
                out.append("team %s: '%s' is missing or empty" % (tid, key))
        if tid in seen:
            out.append("team %s is listed twice" % tid)
        seen.add(tid)
        for s in t.get("skills") or []:
            if s not in skills:
                out.append("team %s names a skill that does not exist: %s" % (tid, s))
        for a in t.get("agents") or []:
            if a not in agents:
                out.append("team %s names a subagent that does not exist: %s" % (tid, a))
        if t.get("start") and t["start"] not in (t.get("skills") or []):
            out.append("team %s: start skill %s is not in its skill list" % (tid, t["start"]))
        for tool in t.get("tools") or []:
            if not str(tool).startswith("ees "):
                out.append("team %s: tool '%s' is not an ees command" % (tid, tool))
    used = set(s for t in data["teams"] for s in (t.get("skills") or []))
    for s in sorted(set(skills) - used):
        out.append("skill %s belongs to no team" % s)
    return out


def render(data, name=None):
    """Return (text, ok)."""
    if data.get("error"):
        return "ees: " + data["error"], False
    if name:
        t = find(data, name)
        if not t:
            return "ees: no team '%s'. Teams: %s" % (name, ", ".join(x["id"] for x in data["teams"])), False
        out = ["%s (%s)" % (t["title"], t["id"]), "  " + t["scope"], "", "  Start with the skill: %s" % t["start"],
               "  Skills: " + ", ".join(t["skills"])]
        if t.get("agents"):
            out.append("  Subagents: " + ", ".join(t["agents"]))
        out.append("  Tools:")
        out += ["    " + x for x in t["tools"]]
        out.append("  Gates (all must hold before the work is called done):")
        out += ["    - " + x.replace("`", "") for x in t["gates"]]
        return "\n".join(out), True
    out = ["EES teams (details: ees team <id>; external kits per team: teams/CATALOG.md)", ""]
    for t in data["teams"]:
        out.append("%-9s %s" % (t["id"], t["scope"]))
        out.append("%-9s start: %s | tools: %s" % ("", t["start"], ", ".join(t["tools"])))
    return "\n".join(out), True
