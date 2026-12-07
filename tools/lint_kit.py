#!/usr/bin/env python3
"""EES Fable MAX static lint (layer L0). Stdlib only.

Usage: python3 tools/lint_kit.py [--out results.json]
Checks JSON, shell and Python syntax, skill and agent frontmatter, cross references, pins and text hygiene.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, "kit")
RES = []
SKILL_KEYS = {"name", "description", "argument-hint", "disable-model-invocation", "context", "agent"}
AGENT_KEYS = {"name", "description", "disallowedTools", "tools", "model"}
REQUIRED_KIT = [
    "AGENTS.md", "CLAUDE.md", "REVIEW.md", "dot-gitignore", ".claude/settings.json", ".claude/hooks/guard.sh", ".claude/hooks/ees_guard.py",
    ".claude/rules/security.md", ".claude/rules/tests.md", ".claude/rules/re-cases.md", ".claude/rules/craft.md",
    "docs/STATE.md", "docs/GLOSSARY.md", "docs/TOOLS.md", "docs/decisions/0000-template.md", "docs/handoffs/TEMPLATE.md",
    "docs/specs/_template/brief.md", "docs/specs/_template/spec.md", "docs/specs/_template/design.md", "docs/specs/_template/tasks.md",
    "docs/evidence/README.md", "docs/release/CHECKLIST.md", "re/mcp.re.json",
    "cases/_template/SCOPE.md", "cases/_template/FIXITY.md", "cases/_template/EVIDENCE.md", "cases/_template/HYPOTHESES.md",
    "cases/_template/SPEC.md", "cases/_template/DIFF.md",
    "craft/_template/BRIEF.md", "craft/_template/STUDY.md", "craft/_template/PARITY.md",
]
REQUIRED_SKILLS = ["ees-start", "ees-intake", "ees-spec", "ees-plan", "ees-build", "verify", "ees-review", "ees-ship", "ees-diagnose", "ees-memory",
                   "ees-tool-intake", "ees-map", "ees-re-intake", "ees-re-triage", "ees-re-spec", "ees-re-rebuild", "ees-craft-study", "ees-craft-parity",
                   "ees-design", "ees-research", "ees-content", "ees-office", "ees-cad"]
REQUIRED_AGENTS = ["ees-verifier", "ees-reviewer", "ees-security", "ees-re-analyst"]
REQUIRED_REPO = ["README.md", "LICENSE", "VERSION", "CHANGELOG.md", "install.sh", "bin/ees", "lib/common.sh", "lib/ees_doctor.py",
                 "docs/ARCHITECTURE.md", "docs/SECURITY.md", "docs/TESTING.md", "docs/STACK.md", "docs/TROUBLESHOOTING.md", "docs/ACCEPTANCE.md",
                 "docs/WINDOWS-WSL2.md", "prompts/FIRST_RUN.md", "docs/TEAMS.md", "docs/HARNESSES.md", "docs/BENCHMARK.md", "docs/WORKER-LINK.md",
                 "teams/teams.json", "teams/CATALOG.md", "bench/bench.py", "bench/RULES.md", "bench/README.md",
                 "lib/eesx/cli.py", "lib/eesx/core.py", "lib/eesx/harness.py", "lib/eesx/teams.py"]
# Benchmark tasks and stored solver output are data: they may hold broken files on purpose. Only the secret scan reads them.
DATA_DIRS = ("bench/tasks", "bench/results")
TEXT_EXT = (".md", ".json", ".sh", ".py", ".yml", ".yaml", ".env", ".jsonl", ".txt")


def check(cid, name, ok, detail="", critical=False):
    RES.append({"id": cid, "layer": "L0", "name": name, "status": "PASS" if ok else "FAIL", "critical": bool(critical),
                "detail": "" if ok else str(detail)[:700]})
    return ok


def files(top, exts=None, data=False):
    out = []
    for base, dirs, fs in os.walk(top):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")
                   and (data or os.path.relpath(os.path.join(base, d), ROOT).replace(os.sep, "/") not in DATA_DIRS)]
        for f in fs:
            if exts is None or f.endswith(exts) or (exts == ("",) and "." not in f):
                out.append(os.path.join(base, f))
    return sorted(out)


def rel(p):
    return os.path.relpath(p, ROOT)


def frontmatter(path):
    """Tiny YAML subset: key: value pairs and one level of '- item' lists. Returns (dict, body) or (None, text)."""
    txt = open(path, encoding="utf-8").read()
    if not txt.startswith("---\n"):
        return None, txt
    end = txt.find("\n---\n", 4)
    if end < 0:
        return None, txt
    fm, key = {}, None
    for line in txt[4:end].split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            fm[key] = val.strip('"').strip("'") if val else []
        elif re.match(r"^\s+-\s+", line) and key and isinstance(fm.get(key), list):
            fm[key].append(line.split("-", 1)[1].strip().strip('"').strip("'"))
        else:
            fm["__bad__"] = line
    return fm, txt[end + 5:]


def team_checks(names, anames):
    """v2: teams, checker tools, harness adapters and the benchmark rule."""
    import ast
    sys.path.insert(0, os.path.join(ROOT, "lib"))
    probs = []
    try:
        from eesx import teams as tm
        data = tm.load(ROOT)
        probs = tm.problems(data, names, anames)
        ids = [t.get("id") for t in data.get("teams", [])]
        if ids != ["build", "design", "research", "content", "office", "cad"]:
            probs.append("teams are %s" % ids)
    except Exception as e:
        probs.append("teams.json unreadable: %s" % e)
    check("L0.teams", "teams.json: enam tim, tiap skill dan subagent yang disebut ada, tiap skill kit punya tim", not probs, probs[:8], True)

    std = set(getattr(sys, "stdlib_module_names", ())) | {"eesx", "__future__"}
    bad, mods = [], files(os.path.join(ROOT, "lib", "eesx"), (".py",))
    for p in mods if getattr(sys, "stdlib_module_names", None) else []:
        try:
            tree = ast.parse(open(p, encoding="utf-8").read())
        except SyntaxError:
            continue
        guarded = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)):
                        guarded.add(id(sub))
        for node in ast.walk(tree):
            if id(node) in guarded:
                continue
            tops = []
            if isinstance(node, ast.Import):
                tops = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                tops = [node.module.split(".")[0]]
            bad += ["%s imports %s" % (rel(p), t) for t in tops if t not in std]
    check("L0.tools.stdlib", "Alat tim (lib/eesx, %d modul) hanya memakai pustaka standar Python" % len(mods), len(mods) >= 18 and not bad, bad[:8], True)

    try:
        from eesx import cli, harness
        kinds = {k[0] if isinstance(k, (tuple, list)) else k for k in getattr(cli, "KINDS", [])}
        hdoc = open(os.path.join(ROOT, "docs", "HARNESSES.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(ROOT, "docs", "HARNESSES.md")) else ""
        miss = [h for h in harness.IDS if "`%s`" % h not in hdoc]
        check("L0.harness.docs", "docs/HARNESSES.md menjelaskan ketujuh target `ees harness` berikut tingkat guard-nya", not miss and "NOT_RUN" in hdoc, miss)
        tdoc = open(os.path.join(ROOT, "docs", "TEAMS.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(ROOT, "docs", "TEAMS.md")) else ""
        miss = [k for k in sorted(kinds) if "ees check %s" % k not in tdoc]
        check("L0.tools.docs", "docs/TEAMS.md menyebut setiap jenis `ees check` (%d jenis)" % len(kinds), len(kinds) >= 9 and not miss, miss)
    except Exception as e:
        check("L0.harness.docs", "docs/HARNESSES.md menjelaskan ketujuh target `ees harness`", False, e)
        check("L0.tools.docs", "docs/TEAMS.md menyebut setiap jenis `ees check`", False, e)

    import hashlib
    rules = os.path.join(ROOT, "bench", "RULES.md")
    latest = os.path.join(ROOT, "bench", "results", "LATEST")
    detail, ok = "", os.path.isfile(rules)
    if ok and os.path.isfile(latest):
        run = open(latest).read().strip()
        try:
            man = json.load(open(os.path.join(ROOT, "bench", "results", run, "MANIFEST.json")))
            now = hashlib.sha256(open(rules, "rb").read()).hexdigest()
            ok, detail = man.get("rules_sha256") == now, "run %s: manifest %s, RULES.md %s" % (run, str(man.get("rules_sha256"))[:12], now[:12])
        except Exception as e:
            ok, detail = False, "run %s: %s" % (run, e)
    check("L0.bench.rules", "Aturan skor benchmark (bench/RULES.md) sama dengan yang dicatat sebelum run terakhir", ok, detail, True)
    tasks = os.path.join(ROOT, "bench", "tasks")
    names = sorted(d for d in os.listdir(tasks) if os.path.isfile(os.path.join(tasks, d, "hidden", "check.py"))) if os.path.isdir(tasks) else []
    errata = open(os.path.join(ROOT, "bench", "ERRATA.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(ROOT, "bench", "ERRATA.md")) else ""
    changed = [n for n in names if os.path.isfile(os.path.join(tasks, n, "hidden", "check_orig.py"))]
    miss = [n for n in changed if n not in errata]
    check("L0.bench.errata", "Setiap checker benchmark yang dikoreksi (%d dari %d) punya versi asli dan dijelaskan di bench/ERRATA.md" % (len(changed), len(names)),
          len(names) == 15 and not miss, miss or "tugas: %d" % len(names))


def main():
    bad = []
    for p in files(ROOT, (".json",)):
        try:
            json.load(open(p, encoding="utf-8"))
        except Exception as e:
            bad.append("%s: %s" % (rel(p), e))
    check("L0.json", "Semua file JSON valid", not bad, bad, True)

    s = {}
    try:
        s = json.load(open(os.path.join(KIT, ".claude", "settings.json")))
    except Exception:
        pass
    sb, pm = s.get("sandbox") or {}, s.get("permissions") or {}
    ok = (sb.get("enabled") is True and sb.get("failIfUnavailable") is True and sb.get("allowUnsandboxedCommands") is False
          and pm.get("disableBypassPermissionsMode") == "disable" and pm.get("defaultMode") in ("default", "acceptEdits", "plan"))
    check("L0.settings.security", "settings.json: sandbox ketat, bypass mati, mode aman", ok, json.dumps({"sandbox": {k: v for k, v in sb.items() if not isinstance(v, dict)}, "mode": pm.get("defaultMode")}), True)
    rules = (pm.get("allow") or []) + (pm.get("ask") or []) + (pm.get("deny") or [])
    badr = [r for r in rules if not re.match(r"^[A-Za-z_]+(\(.+\))?$", r)] + [r for r in pm.get("allow") or [] if r in ("Bash", "Bash(*)", "*", "Edit", "Write")]
    check("L0.settings.rules", "settings.json: %d aturan izin berbentuk benar, tidak ada allow yang terlalu lebar" % len(rules), len(rules) > 30 and not badr, badr)
    cmds = [h.get("command", "") for ev in (s.get("hooks") or {}).values() for g in ev for h in g.get("hooks", [])]
    need = ["guard.sh bash", "guard.sh files", "guard.sh format", "guard.sh session"]
    check("L0.settings.hooks", "settings.json: empat hook terpasang lewat `bash ... guard.sh <mode>` (tidak bergantung bit eksekusi)",
          all(any(n in c and c.startswith("bash ") and ("$CLAUDE_PROJECT_DIR" in c or "${CLAUDE_PROJECT_DIR" in c) for c in cmds) for n in need), cmds, True)
    cred = sb.get("credentials") or {}
    check("L0.settings.credentials", "settings.json: file dan variabel kredensial disembunyikan dari sandbox",
          len(cred.get("files") or []) >= 8 and len(cred.get("envVars") or []) >= 6 and all(x.get("mode") == "deny" for x in (cred.get("files") or []) + (cred.get("envVars") or [])), cred)
    check("L0.settings.denywrite", "settings.json: .claude dan .ees tidak bisa ditulis dari sandbox", {".claude", ".ees"} <= set((sb.get("filesystem") or {}).get("denyWrite") or []), sb.get("filesystem"), True)

    miss = [f for f in REQUIRED_KIT if not os.path.isfile(os.path.join(KIT, f))]
    check("L0.kit.files", "Kit berisi %d file wajib (template, aturan, hook)" % len(REQUIRED_KIT), not miss, miss, True)
    miss = [f for f in REQUIRED_REPO if not os.path.isfile(os.path.join(ROOT, f))]
    check("L0.repo.files", "Repo berisi %d file wajib (installer, CLI, docs)" % len(REQUIRED_REPO), not miss, miss)

    sdir = os.path.join(KIT, ".claude", "skills")
    names = sorted(d for d in os.listdir(sdir) if os.path.isdir(os.path.join(sdir, d))) if os.path.isdir(sdir) else []
    bad, human = [], []
    for n in names:
        p = os.path.join(sdir, n, "SKILL.md")
        if not os.path.isfile(p):
            bad.append("%s: SKILL.md tidak ada" % n)
            continue
        fm, body = frontmatter(p)
        if fm is None or "__bad__" in fm:
            bad.append("%s: frontmatter rusak" % n)
            continue
        if fm.get("name") != n:
            bad.append("%s: name '%s' tidak sama dengan nama folder" % (n, fm.get("name")))
        d = fm.get("description") or ""
        if not isinstance(d, str) or not 40 <= len(d) <= 1024:
            bad.append("%s: description harus 40 sampai 1024 karakter (%d)" % (n, len(d)))
        extra = set(fm) - SKILL_KEYS
        if extra:
            bad.append("%s: kunci frontmatter tidak dikenal %s" % (n, sorted(extra)))
        if len(body.strip()) < 200 or body.count("\n") > 400 or os.path.getsize(p) > 6000:
            bad.append("%s: isi terlalu pendek, terlalu panjang, atau lebih dari 6 KB" % n)
        if fm.get("disable-model-invocation") == "true":
            human.append(n)
        if fm.get("agent") and not os.path.isfile(os.path.join(KIT, ".claude", "agents", fm["agent"] + ".md")):
            bad.append("%s: agent '%s' tidak ada" % (n, fm["agent"]))
    check("L0.skills.frontmatter", "Skill: %d skill dengan frontmatter valid" % len(names), names and not bad, bad, True)
    miss = [n for n in REQUIRED_SKILLS if n not in names]
    check("L0.skills.set", "Skill: %d skill wajib ada (build, RE, craft, bedah, pendukung, lima tim)" % len(REQUIRED_SKILLS), not miss, miss, True)
    check("L0.skills.human", "Skill gate manusia (ship, tool-intake, re-rebuild) tidak bisa dipanggil model", {"ees-ship", "ees-tool-intake", "ees-re-rebuild"} <= set(human), human, True)

    adir = os.path.join(KIT, ".claude", "agents")
    anames, bad = [], []
    for f in sorted(os.listdir(adir)) if os.path.isdir(adir) else []:
        if not f.endswith(".md"):
            continue
        n = f[:-3]
        anames.append(n)
        fm, body = frontmatter(os.path.join(adir, f))
        if fm is None or "__bad__" in fm or fm.get("name") != n or not (40 <= len(fm.get("description") or "") <= 1024) or set(fm) - AGENT_KEYS or len(body.strip()) < 150:
            bad.append(n)
        elif not {"Edit", "Write"} <= {x.strip() for x in (fm.get("disallowedTools") or "").split(",")}:
            bad.append("%s: harus melarang Edit dan Write (disallowedTools)" % n)
    check("L0.agents", "Subagent: %d subagent valid dan tidak bisa mengedit file" % len(anames), set(REQUIRED_AGENTS) <= set(anames) and not bad, bad, True)

    bad = []
    for p in files(os.path.join(KIT, ".claude", "rules"), (".md",)):
        fm, body = frontmatter(p)
        if fm is not None and ("__bad__" in fm or set(fm) - {"paths"} or not isinstance(fm.get("paths"), list) or not fm["paths"]):
            bad.append(rel(p))
        if len(body.strip()) < 100:
            bad.append(rel(p) + " (kosong)")
    check("L0.rules", "Rules: frontmatter paths valid", not bad, bad)

    known = set(names) | set(anames)
    ignore = {"ees-fable-max", "ees-new", "ees-tmp", "ees-test", "ees-ci", "ees-scratch", "ees-mcp-probe", "ees-src", "ees-sbx-probe", "ees-evidence"}
    bad = []
    for p in files(ROOT, (".md",)):
        if "/tests/" in p or "/evidence/" in p:
            continue
        for tok in set(re.findall(r"[`/](ees-[a-z][a-z0-9-]*|verify)`", open(p, encoding="utf-8").read())):
            if tok not in known and tok not in ignore:
                bad.append("%s -> %s" % (rel(p), tok))
    check("L0.xref.skills", "Rujukan silang: semua nama skill dan subagent yang disebut di docs benar-benar ada", not bad, bad[:12])
    cl = open(os.path.join(KIT, "CLAUDE.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(KIT, "CLAUDE.md")) else ""
    miss = [n for n in names + anames if "`%s`" % n not in cl]
    check("L0.xref.claude_md", "CLAUDE.md menyebut semua skill dan subagent kit, dan mengimpor AGENTS.md", cl.startswith("@AGENTS.md") and not miss, miss)
    ag = open(os.path.join(KIT, "AGENTS.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(KIT, "AGENTS.md")) else ""
    heads = ["## Project", "## Commands", "## How we work", "## Definition of done", "## Hard rules", "## Memory", "## Communication"]
    check("L0.agents_md", "AGENTS.md: di bawah 200 baris dan punya semua bagian", ag.count("\n") < 200 and all(h in ag for h in heads), [h for h in heads if h not in ag])

    bad = []
    for p in files(ROOT, (".md",)):
        txt = open(p, encoding="utf-8").read()
        for m in re.finditer(r"\]\(([^)\s]+)\)", txt):
            t = m.group(1).split("#")[0]
            if not t or re.match(r"^[a-z]+:", t) or t.startswith("<"):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), t))):
                bad.append("%s -> %s" % (rel(p), t))
    check("L0.links", "Tautan relatif di semua Markdown mengarah ke file yang ada", not bad, bad[:12])

    bad = []
    for p in files(ROOT, (".sh",)):
        r = subprocess.run(["bash", "-n", p], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            bad.append("%s: %s" % (rel(p), r.stderr.strip()[:120]))
    check("L0.shell.syntax", "Semua skrip shell lolos bash -n", not bad, bad, True)
    if shutil.which("shellcheck"):
        r = subprocess.run(["shellcheck", "-S", "error", "-x"] + files(ROOT, (".sh",)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=ROOT)
        check("L0.shell.shellcheck", "shellcheck tanpa temuan tingkat error", r.returncode == 0, r.stdout[-600:])
    bad = []
    tmp = tempfile.mkdtemp()
    for p in files(ROOT, (".py",)) + [os.path.join(ROOT, "bin", "ees")]:
        try:
            compile(open(p, encoding="utf-8").read(), p, "exec")
        except SyntaxError as e:
            bad.append("%s: %s" % (rel(p), e))
    shutil.rmtree(tmp, ignore_errors=True)
    check("L0.python.syntax", "Semua file Python lolos kompilasi", not bad, bad, True)

    pins = {}
    pe = os.path.join(ROOT, "addons", "pins.env")
    if os.path.isfile(pe):
        for line in open(pe):
            m = re.match(r'^([A-Z0-9_]+)="?([^"\n]*)"?$', line.strip())
            if m:
                pins[m.group(1)] = m.group(2)
    try:
        rea = " ".join(json.load(open(os.path.join(KIT, "re", "mcp.re.json")))["mcpServers"]["rea"]["args"])
        pw = " ".join(json.load(open(os.path.join(ROOT, "addons", "browser.mcp.json")))["mcpServers"]["playwright"]["args"])
    except Exception as e:
        rea = pw = str(e)
    check("L0.pins.consistent", "Pin versi konsisten antara pins.env dan konfigurasi MCP", pins.get("REA_PKG", "?") in rea and pins.get("PLAYWRIGHT_MCP_PKG", "?") in pw, "%s | %s | %s" % (pins, rea, pw), True)
    bad = []
    for p in files(os.path.join(ROOT, "kit")) + files(os.path.join(ROOT, "addons")) + [os.path.join(ROOT, "install.sh")]:
        if p.endswith((".json", ".sh", ".env")) and re.search(r"@latest\b", open(p, encoding="utf-8", errors="replace").read()):
            bad.append(rel(p))
    check("L0.pins.nolatest", "Tidak ada @latest di kit, add-on atau installer", not bad, bad, True)
    ees = open(os.path.join(ROOT, "bin", "ees"), encoding="utf-8").read()
    inst = open(os.path.join(ROOT, "install.sh"), encoding="utf-8").read()
    scripts = {f[:-3] for f in os.listdir(os.path.join(ROOT, "addons")) if f.endswith(".sh")}
    listed = set(re.findall(r'^    "([a-z]+)": "', ees, re.M))
    prof = set(" ".join(re.findall(r'(?:std|max)\) ADDONS="([^"]*)"', inst)).split())
    check("L0.addons.consistent", "Add-on: daftar di ees, skrip di addons/ dan profil installer cocok", scripts == listed and prof <= scripts and scripts, "skrip=%s ees=%s profil=%s" % (sorted(scripts), sorted(listed), sorted(prof)))

    ver = open(os.path.join(ROOT, "VERSION")).read().strip() if os.path.isfile(os.path.join(ROOT, "VERSION")) else ""
    chl = open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(ROOT, "CHANGELOG.md")) else ""
    check("L0.version", "VERSION berformat semver dan tercatat di CHANGELOG", bool(re.match(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?$", ver)) and ver in chl, ver)

    bad, secret = [], []
    pat = re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    for p in files(ROOT, data=True):
        if not p.endswith(TEXT_EXT) and os.path.basename(p) not in ("ees", "LICENSE", "VERSION", "dot-gitignore"):
            continue
        raw = open(p, "rb").read()
        txt = raw.decode("utf-8", "replace")
        if pat.search(txt):
            secret.append(rel(p))
        if rel(p).replace(os.sep, "/").startswith(DATA_DIRS):
            continue
        if b"\r\n" in raw or (raw and not raw.endswith(b"\n")):
            bad.append("%s (CRLF atau tanpa newline akhir)" % rel(p))
        if "\u2014" in txt or "\u2013" in txt:
            bad.append("%s (em atau en dash)" % rel(p))
    check("L0.text.hygiene", "Teks bersih: LF, newline akhir, tanpa em atau en dash", not bad, bad[:12])
    check("L0.text.nosecrets", "Tidak ada pola token atau kunci rahasia di repo", not secret, secret, True)
    old = [rel(p) for p in files(ROOT, (".md", ".json", ".sh", ".py")) if "/tools/lint_kit.py" not in p and re.search(r"\bues-[a-z]|UES-MAX", open(p, encoding="utf-8", errors="replace").read())]
    check("L0.text.noleftover", "Tidak ada sisa nama lama (ues-, UES-MAX)", not old, old)

    team_checks(names, anames)

    fails = [r for r in RES if r["status"] != "PASS"]
    for r in RES:
        print("%s  %-26s %s%s" % (r["status"], r["id"], r["name"], ("\n      " + r["detail"]) if r["detail"] else ""))
    print("\n%d checks, %d failed" % (len(RES), len(fails)))
    if "--out" in sys.argv:
        json.dump({"suite": "lint", "checks": RES}, open(sys.argv[sys.argv.index("--out") + 1], "w"), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
