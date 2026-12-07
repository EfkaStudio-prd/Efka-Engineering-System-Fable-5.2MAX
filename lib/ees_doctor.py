"""Doctor and self-test for EES Fable MAX. Python 3.8+, stdlib only."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

MIN_CLAUDE = (2, 1, 314)
TESTED_CLAUDE = "2.1.331"
ICON = {"PASS": "[PASS]", "WARN": "[WARN]", "FAIL": "[FAIL]", "INFO": "[INFO]"}


def _run(cmd, timeout=20, cwd=None):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout, cwd=cwd,
                           stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as e:
        return 1, "", str(e)


def _ver(s):
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", s or "")
    return tuple(int(x) for x in m.groups()) if m else None


def node_ok(v):
    """REA 7.0.0 engines: ^22.23.4 || ^24.22.1 || >=26.12.1"""
    if not v:
        return False
    return (v[0] == 22 and v >= (22, 23, 4)) or (v[0] == 24 and v >= (24, 22, 1)) or v >= (26, 12, 1)


def C(cid, name, status, detail="", fix=""):
    return {"id": cid, "name": name, "status": status, "detail": detail, "fix": fix}


def _osrelease():
    try:
        return open("/proc/sys/kernel/osrelease").read().strip()
    except OSError:
        return ""


def is_wsl():
    return "microsoft" in _osrelease().lower()


def sandbox_probe():
    """Return (ok, detail). Runs the same kind of bubblewrap call Claude Code needs."""
    if not shutil.which("bwrap"):
        return False, "bwrap tidak ada"
    rc, out, err = _run(["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-net", "true"], 15)
    return rc == 0, (err or out or "rc=%d" % rc)[-200:]


def apparmor_restricted():
    try:
        return open("/proc/sys/kernel/apparmor_restrict_unprivileged_userns").read().strip() == "1"
    except OSError:
        return False


def _chosen_harness(ees_home):
    """Harness names chosen with install.sh --harness (never includes claude)."""
    try:
        val = json.load(open(os.path.join(ees_home, "install.json"))).get("harness") or ""
    except Exception:
        return []
    return [h for h in str(val).replace(" ", ",").split(",") if h and h != "claude"]


def system_checks(root, ees_home):
    out = []
    rel = _osrelease()
    if os.name == "nt" or sys.platform.startswith(("win", "cygwin", "msys")):
        out.append(C("sys.os", "Sistem operasi", "FAIL", "Windows native tidak punya sandbox", "Jalankan di WSL2 (lihat docs/WINDOWS-WSL2.md)"))
    elif sys.platform == "darwin":
        out.append(C("sys.os", "Sistem operasi", "WARN", "macOS belum diuji untuk rilis ini", ""))
    elif is_wsl():
        wsl2 = "wsl2" in rel.lower() or "microsoft-standard" in rel.lower()
        out.append(C("sys.os", "Sistem operasi", "PASS" if wsl2 else "FAIL", "WSL2 (%s)" % rel if wsl2 else "WSL1 (%s)" % rel,
                     "" if wsl2 else "Upgrade distro ke WSL2: wsl --set-version <distro> 2"))
    else:
        out.append(C("sys.os", "Sistem operasi", "PASS", "Linux (%s)" % rel))
    v = sys.version_info
    out.append(C("sys.python", "Python 3.8+", "PASS" if v >= (3, 8) else "FAIL", "%d.%d.%d" % v[:3], "sudo apt-get install -y python3"))
    if shutil.which("git"):
        rc, o, _ = _run(["git", "--version"])
        out.append(C("sys.git", "git", "PASS", o))
        rc, o, _ = _run(["git", "config", "--global", "user.email"])
        out.append(C("sys.git_identity", "Identitas git", "PASS" if o else "WARN", o or "belum diset",
                     "" if o else 'git config --global user.name "Nama" && git config --global user.email "email"'))
    else:
        out.append(C("sys.git", "git", "FAIL", "tidak ada", "sudo apt-get install -y git"))
    claude = shutil.which("claude")
    if claude:
        rc, o, e = _run(["claude", "--version"], 30)
        cv = _ver(o or e)
        if cv and cv >= MIN_CLAUDE:
            out.append(C("sys.claude", "Claude Code", "PASS", "%s (diuji dengan %s, minimum %s)" % (".".join(map(str, cv)), TESTED_CLAUDE, ".".join(map(str, MIN_CLAUDE)))))
        else:
            out.append(C("sys.claude", "Claude Code", "FAIL", "versi %s terlalu lama atau tidak terbaca" % (o or e or "?")[:60],
                         "claude update   (atau jalankan ulang install.sh)"))
        rc, o, e = _run(["claude", "auth", "status"], 30)
        if os.environ.get("ANTHROPIC_API_KEY"):
            out.append(C("sys.auth", "Login Claude", "INFO", "memakai ANTHROPIC_API_KEY dari environment"))
        else:
            logged, detail = rc == 0, ((o or e).splitlines()[0][:100] if (o or e) else "rc=%d" % rc)
            try:
                j = json.loads(o)
                if isinstance(j, dict) and "loggedIn" in j:
                    logged = bool(j["loggedIn"])
                    detail = "sudah login (%s)" % (j.get("authMethod") or "ok") if logged else "belum login"
            except Exception:
                pass
            out.append(C("sys.auth", "Login Claude", "PASS" if logged else "WARN", detail, "" if logged else "Jalankan `claude`, lalu /login"))
    else:
        other = _chosen_harness(ees_home)
        if other:
            out.append(C("sys.claude", "Claude Code", "INFO", "tidak dipasang; harness yang dipilih saat instalasi: %s" % ", ".join(other)))
        else:
            out.append(C("sys.claude", "Claude Code", "FAIL", "tidak ada di PATH", "Jalankan ulang install.sh, lalu buka terminal baru"))
    found = []
    for name, binname in (("codex", "codex"), ("gemini", "gemini"), ("opencode", "opencode"), ("copilot", "copilot"), ("cursor", "cursor-agent")):
        if shutil.which(binname):
            rc, o, e = _run([binname, "--version"], 20)
            v = _ver(o or e)
            found.append("%s %s" % (name, ".".join(map(str, v)) if v else "?"))
    if found:
        out.append(C("sys.harness", "Agent coding lain di PATH", "INFO", ", ".join(found)))
    for b, pkg in (("bwrap", "bubblewrap"), ("socat", "socat")):
        out.append(C("sys." + b, "Sandbox: " + pkg, "PASS" if shutil.which(b) else "FAIL", shutil.which(b) or "tidak ada",
                     "" if shutil.which(b) else "sudo apt-get install -y bubblewrap socat"))
    if shutil.which("bwrap"):
        ok, detail = sandbox_probe()
        fix = ""
        if not ok:
            fix = "bash %s/install.sh --fix-sandbox" % root if apparmor_restricted() else "Lihat docs/TROUBLESHOOTING.md bagian sandbox"
        out.append(C("sys.sandbox", "Sandbox: bubblewrap bisa jalan", "PASS" if ok else "FAIL", "ok" if ok else detail, fix))
    node = shutil.which("node")
    if node:
        rc, o, _ = _run(["node", "--version"])
        nv = _ver(o)
        out.append(C("sys.node", "Node.js untuk add-on RE dan browser", "PASS" if node_ok(nv) else "WARN", o,
                     "" if node_ok(nv) else "ees add node   (REA butuh Node ^22.23.4, ^24.22.1 atau >=26.12.1)"))
    else:
        out.append(C("sys.node", "Node.js untuk add-on RE dan browser", "WARN", "tidak ada", "ees add node"))
    base = os.environ.get("ANTHROPIC_BASE_URL", "")
    if base and "api.anthropic.com" not in base:
        out.append(C("sys.gateway", "Jalur model", "WARN", "ANTHROPIC_BASE_URL=%s (gateway, bukan jalur resmi)" % base[:60],
                     "Pakai jalur resmi untuk sesi yang menulis kode; gateway hanya untuk baca sampai lolos pilot"))
    else:
        out.append(C("sys.gateway", "Jalur model", "PASS", "jalur resmi"))
    try:
        kb = int(re.search(r"MemTotal:\s+(\d+)", open("/proc/meminfo").read()).group(1))
        gb = kb / 1048576.0
        out.append(C("sys.ram", "RAM", "PASS" if gb >= 7.5 else "WARN", "%.1f GB" % gb,
                     "" if gb >= 7.5 else "RAM kecil: satu tool berat sekali jalan"))
    except Exception:
        pass
    try:
        free = shutil.disk_usage(os.path.expanduser("~")).free / 1e9
        out.append(C("sys.disk", "Ruang disk", "PASS" if free >= 2 else "WARN", "%.1f GB bebas" % free))
    except Exception:
        pass
    lb = os.path.join(os.path.expanduser("~"), ".local", "bin")
    out.append(C("sys.path", "PATH berisi ~/.local/bin", "PASS" if lb in os.environ.get("PATH", "").split(os.pathsep) else "WARN", lb,
                 "Buka terminal baru, atau: export PATH=\"$HOME/.local/bin:$PATH\""))
    rec = os.path.join(ees_home, "install.json")
    if os.path.isfile(rec):
        try:
            j = json.load(open(rec))
            out.append(C("sys.install", "Catatan instalasi", "INFO", "profil %s, add-on: %s" % (j.get("profile", "?"), ", ".join(j.get("addons", [])) or "-")))
        except Exception:
            pass
    return out


def load_guard(proj):
    path = os.path.join(proj, ".claude", "hooks", "ees_guard.py")
    spec = importlib.util.spec_from_file_location("ees_guard_project", path)
    mod = importlib.util.module_from_spec(spec)
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


def selftest(root, proj):
    """Run every guard fixture against the project's own hooks. Returns (count, [failures])."""
    bad, n = [], 0
    try:
        g = load_guard(proj)
    except Exception as e:
        return 0, ["guard tidak bisa dimuat: %s" % e]
    fx = os.path.join(root, "tests", "fixtures")
    home = os.path.expanduser("~")
    try:
        for line in open(os.path.join(fx, "guard_bash.jsonl"), encoding="utf-8"):
            if line.strip():
                exp, cmd = json.loads(line)[:2]
                n += 1
                r = g.check_bash(cmd)
                if (r is not None) != (exp == "B"):
                    bad.append("bash exp=%s got=%r :: %r" % (exp, r, cmd))
        for line in open(os.path.join(fx, "guard_files.jsonl"), encoding="utf-8"):
            if line.strip():
                row = json.loads(line)
                if len(row) > 3:
                    continue
                exp, tool, path = row
                n += 1
                r = g.check_file(tool, path.replace("{P}", proj).replace("{H}", home), proj, proj, home)
                if (r is not None) != (exp == "B"):
                    bad.append("files exp=%s got=%r :: %s %r" % (exp, r, tool, path))
    except Exception as e:
        bad.append("fixture error: %s" % e)
    wrapper = os.path.join(proj, ".claude", "hooks", "guard.sh")
    cases = [("bash", '{"tool_input":{"command":"git status"}}', 0), ("bash", '{"tool_input":{"command":"git push --force"}}', 2),
             ("bash", "not json", 2), ("bash", "{}", 2), ("files", '{"tool_name":"Write","tool_input":{"file_path":".env"}}', 2),
             ("files", '{"tool_name":"Read","tool_input":{"file_path":"README.md"}}', 0), ("session", "", 0), ("format", "garbage", 0)]
    env = dict(os.environ, CLAUDE_PROJECT_DIR=proj)
    for mode, payload, want in cases:
        n += 1
        try:
            p = subprocess.run(["bash", wrapper, mode], input=payload, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=20, cwd=proj, env=env)
            if p.returncode != want:
                bad.append("wrapper %s %r exp rc=%d got rc=%d" % (mode, payload[:40], want, p.returncode))
        except Exception as e:
            bad.append("wrapper %s error: %s" % (mode, e))
    return n, bad


def project_checks(root, proj, kit_version):
    out = []
    man_p = os.path.join(proj, ".ees", "manifest.json")
    guard_p = os.path.join(proj, ".claude", "hooks", "ees_guard.py")
    at_home = os.path.realpath(proj) == os.path.realpath(os.path.expanduser("~"))
    if at_home or (not os.path.isfile(man_p) and not os.path.isfile(guard_p)):
        return [C("proj.none", "Proyek", "INFO", "%s bukan proyek EES" % proj, "ees new <nama>  atau  ees init")]
    man = {}
    try:
        man = json.load(open(man_p, encoding="utf-8"))
        same = man.get("kit_version") == kit_version
        out.append(C("proj.manifest", "Manifest kit", "PASS" if same else "WARN", "versi %s" % man.get("kit_version"),
                     "" if same else "ees update   (kit terpasang: %s)" % kit_version))
    except Exception as e:
        out.append(C("proj.manifest", "Manifest kit", "WARN", "tidak terbaca (%s)" % e, "ees init"))
    try:
        g = load_guard(proj)
        ok, bad = g._guard_status(proj)
        out.append(C("proj.guardrails", "Guardrail (hook, sandbox, bypass mati)", "PASS" if ok else "FAIL", "ok" if ok else "; ".join(bad), "" if ok else "ees init --force"))
    except Exception as e:
        out.append(C("proj.guardrails", "Guardrail (hook, sandbox, bypass mati)", "FAIL", "guard tidak bisa dimuat: %s" % e, "ees init --force"))
    import hashlib
    changed = []
    for rel, info in (man.get("files") or {}).items():
        if rel.startswith(".claude/hooks/"):
            p = os.path.join(proj, rel)
            if not os.path.isfile(p) or hashlib.sha256(open(p, "rb").read()).hexdigest() != info.get("sha256"):
                changed.append(rel)
    if man:
        out.append(C("proj.hooks_intact", "File hook sama dengan kit", "PASS" if not changed else "WARN", "ok" if not changed else ", ".join(changed),
                     "" if not changed else "Periksa perubahan, atau pulihkan: ees init --force"))
    n, bad = selftest(root, proj)
    out.append(C("proj.selftest", "Uji guard (%d fixture)" % n, "PASS" if n and not bad else "FAIL", "ALL PASS" if n and not bad else "; ".join(bad[:3]),
                 "" if n and not bad else "ees selftest"))
    mcp = os.path.join(proj, ".mcp.json")
    if os.path.isfile(mcp):
        try:
            k = len(json.load(open(mcp)).get("mcpServers") or {})
            out.append(C("proj.mcp", "MCP di scope proyek (maks 4)", "PASS" if k <= 4 else "WARN", "%d server" % k,
                         "" if k <= 4 else "Kurangi; tiap server memakan konteks di setiap turn"))
        except Exception as e:
            out.append(C("proj.mcp", "MCP di scope proyek (maks 4)", "FAIL", ".mcp.json bukan JSON valid (%s)" % e))
    ag = os.path.join(proj, "AGENTS.md")
    if os.path.isfile(ag):
        txt = open(ag, encoding="utf-8", errors="replace").read()
        lines = txt.count("\n") + 1
        out.append(C("proj.agents_md", "AGENTS.md di bawah 200 baris", "PASS" if lines <= 200 else "WARN", "%d baris" % lines))
        todo = txt.count("`<cmd>`")
        if todo:
            out.append(C("proj.commands", "Perintah proyek di AGENTS.md", "INFO", "%d perintah belum diisi" % todo, "Diisi saat gate G2/G3 (ees-plan, ees-build)"))
    else:
        out.append(C("proj.agents_md", "AGENTS.md", "WARN", "tidak ada", "ees init"))
    cm = os.path.join(proj, "CLAUDE.md")
    imp = os.path.isfile(cm) and "@AGENTS.md" in open(cm, encoding="utf-8", errors="replace").read()
    out.append(C("proj.claude_md", "CLAUDE.md mengimpor AGENTS.md", "PASS" if imp else "WARN", "ok" if imp else "tidak",
                 "" if imp else "Tambahkan baris `@AGENTS.md` di CLAUDE.md"))
    out.append(C("proj.git", "Repo git", "PASS" if os.path.isdir(os.path.join(proj, ".git")) else "WARN", "", "git init"))
    try:
        sys.path.insert(0, os.path.join(root, "lib"))
        from eesx import harness
        added = [r for r in harness.status(proj) if r["added"] and r["id"] != "claude"]
        if added:
            weak = [r["id"] for r in added if r["guard"].startswith("none")]
            out.append(C("proj.harness", "Adapter harness lain", "WARN" if weak else "PASS",
                         "; ".join("%s: %s" % (r["id"], r["guard"]) for r in added), "ees harness sync" if weak else ""))
    except Exception as e:
        out.append(C("proj.harness", "Adapter harness lain", "WARN", "tidak terbaca (%s)" % e, "ees harness status"))
    try:
        s = json.load(open(os.path.join(proj, ".claude", "settings.json")))
        broad = [x for x in (s.get("permissions") or {}).get("allow") or [] if x in ("Bash", "Bash(*)", "Edit", "Write", "*")]
        if broad:
            out.append(C("proj.allow", "Aturan allow terlalu lebar", "WARN", ", ".join(broad), "Hapus aturan itu dari .claude/settings.json"))
    except Exception:
        pass
    pend = [r for r, i in (man.get("files") or {}).items() if os.path.isfile(os.path.join(proj, r + ".ees-new"))]
    if pend:
        out.append(C("proj.pending", "File kit yang belum digabung", "WARN", ", ".join(pend), "Gabungkan <file>.ees-new ke file kamu, lalu hapus .ees-new"))
    if is_wsl() and os.path.realpath(proj).startswith("/mnt/"):
        out.append(C("proj.fs", "Lokasi proyek", "WARN", "di bawah /mnt (filesystem Windows): lambat dan izin file beda", "Pindahkan ke ~/ di dalam WSL"))
    return out


def run(root, proj, as_json, ees_home):
    kit_version = open(os.path.join(root, "VERSION")).read().strip()
    checks = system_checks(root, ees_home) + project_checks(root, proj, kit_version)
    summary = {k: sum(1 for c in checks if c["status"] == k) for k in ("PASS", "WARN", "FAIL", "INFO")}
    ready = summary["FAIL"] == 0
    if as_json:
        print(json.dumps({"kit_version": kit_version, "root": root, "project": proj, "checks": checks, "summary": summary, "ready": ready}, indent=1))
    else:
        print("EES Fable MAX %s doctor" % kit_version)
        for c in checks:
            print("%s %-40s %s" % (ICON[c["status"]], c["name"], c["detail"]))
            if c["status"] in ("FAIL", "WARN") and c["fix"]:
                print("       perbaiki: %s" % c["fix"])
        print("")
        print("Hasil: %d PASS, %d WARN, %d FAIL -> %s" % (summary["PASS"], summary["WARN"], summary["FAIL"],
                                                        "SIAP" if ready else "BELUM SIAP (perbaiki yang FAIL)"))
    return 0 if ready else 1
