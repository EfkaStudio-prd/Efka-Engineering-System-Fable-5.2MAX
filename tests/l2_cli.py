"""L2: ees CLI and installer, offline with stub tools."""
import hashlib
import json
import os
import shutil
import sys

from common import EES, ROOT, TMP, check, env_for, new_home, sh, stubs


def l2():
    st = stubs("ok")
    home = new_home("a")
    e = env_for(home, st)
    rc, out, _ = sh(EES + ["version"], env=e)
    ver = open(os.path.join(ROOT, "VERSION")).read().strip()
    check("L2.cli.version", "ees version", rc == 0 and ver in out, out)
    proj = os.path.join(home, "work", "demo-app")
    os.makedirs(os.path.dirname(proj))
    rc, out, err = sh(EES + ["new", proj], env=e)
    need = [".claude/settings.json", ".claude/hooks/guard.sh", ".claude/hooks/ees_guard.py", ".ees/manifest.json", ".gitignore", "AGENTS.md", "CLAUDE.md", "re/mcp.re.json"]
    miss = [f for f in need if not os.path.isfile(os.path.join(proj, f))]
    check("L2.new.files", "ees new: proyek berisi file inti kit", rc == 0 and not miss, "rc=%s miss=%s %s" % (rc, miss, err[:200]), True)
    ag = open(os.path.join(proj, "AGENTS.md")).read() if not miss else ""
    check("L2.new.personalized", "ees new: nama proyek masuk ke AGENTS.md", "- Name: demo-app" in ag, ag[:200])
    x = os.access(os.path.join(proj, ".claude", "hooks", "guard.sh"), os.X_OK)
    check("L2.new.exec", "ees new: hook bisa dieksekusi", x)
    rc, out, _ = sh(["git", "-C", proj, "log", "--oneline"], env=e)
    rc2, st_out, _ = sh(["git", "-C", proj, "status", "--porcelain"], env=e)
    check("L2.new.git", "ees new: repo git dengan commit awal dan working tree bersih", rc == 0 and len(out.strip().splitlines()) == 1 and not st_out.strip(), out + st_out)
    man = json.load(open(os.path.join(proj, ".ees", "manifest.json")))
    bad = [r for r, i in man["files"].items() if hashlib.sha256(open(os.path.join(proj, r), "rb").read()).hexdigest() != i["sha256"]]
    check("L2.new.manifest", "Manifest: hash semua file cocok (%d file)" % len(man["files"]), not bad and man.get("kit_version") == ver, bad)
    rc, _, err = sh(EES + ["new", proj], env=e)
    check("L2.new.nonempty", "ees new menolak folder yang sudah berisi", rc != 0 and "tidak kosong" in err, err)
    h2 = new_home("noid", identity=False)
    rc, out, _ = sh(EES + ["new", os.path.join(h2, "p")], env=env_for(h2, st))
    check("L2.new.noidentity", "ees new tanpa identitas git: tidak gagal, memberi petunjuk", rc == 0 and "identitas belum diset" in out, out[-300:])
    rc, out, _ = sh(EES + ["selftest", proj], env=e)
    check("L2.selftest", "ees selftest di proyek baru: ALL PASS", rc == 0 and "ALL PASS" in out, out[-400:], True)
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=e)
    try:
        d = json.loads(out)
    except Exception:
        d = {"checks": []}
    by = {c["id"]: c for c in d["checks"]}
    want_pass = ["sys.claude", "sys.bwrap", "sys.socat", "sys.sandbox", "sys.node", "proj.manifest", "proj.guardrails", "proj.hooks_intact", "proj.selftest", "proj.claude_md", "proj.git"]
    notp = ["%s=%s" % (k, by.get(k, {}).get("status")) for k in want_pass if by.get(k, {}).get("status") != "PASS"]
    check("L2.doctor.green", "ees doctor: mesin (stub) dan proyek baru lulus semua cek wajib", rc == 0 and d.get("ready") is True and not notp, "rc=%s %s" % (rc, notp), True)
    check("L2.doctor.auth", "ees doctor: belum login hanya WARN, bukan FAIL", by.get("sys.auth", {}).get("status") == "WARN", by.get("sys.auth"))
    rc, out, _ = sh(EES + ["doctor", proj], env=e)
    check("L2.doctor.text", "ees doctor: keluaran teks berakhir dengan SIAP", rc == 0 and "-> SIAP" in out, out[-200:])
    old = env_for(home, stubs("old", claude="2.0.14"))
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=old)
    by2 = {c["id"]: c for c in json.loads(out)["checks"]}
    check("L2.doctor.oldclaude", "ees doctor: Claude Code terlalu lama = FAIL", rc == 1 and by2["sys.claude"]["status"] == "FAIL", by2.get("sys.claude"))
    none = env_for(home, stubs("none", claude=None, bwrap=False))
    none["PATH"] = os.path.join(TMP, "stubs-none") + os.pathsep + "/usr/bin" + os.pathsep + "/bin"
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=none)
    by3 = {c["id"]: c for c in json.loads(out)["checks"]} if out.strip().startswith("{") else {}
    if shutil.which("claude", path=none["PATH"]) or shutil.which("bwrap", path=none["PATH"]):
        check("L2.doctor.missing", "ees doctor: tool yang hilang = FAIL dengan cara memperbaiki", True)
    else:
        check("L2.doctor.missing", "ees doctor: tool yang hilang = FAIL dengan cara memperbaiki", rc == 1 and by3.get("sys.claude", {}).get("status") == "FAIL"
              and by3.get("sys.bwrap", {}).get("status") == "FAIL" and by3["sys.bwrap"]["fix"], out[:300])
    gw = dict(e, ANTHROPIC_BASE_URL="http://127.0.0.1:20128/v1")
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=gw)
    by4 = {c["id"]: c for c in json.loads(out)["checks"]}
    check("L2.doctor.gateway", "ees doctor: gateway non resmi memunculkan WARN", by4["sys.gateway"]["status"] == "WARN", by4.get("sys.gateway"))
    sp = os.path.join(proj, ".claude", "settings.json")
    orig = open(sp).read()
    s = json.loads(orig)
    s["sandbox"]["enabled"] = False
    open(sp, "w").write(json.dumps(s))
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=e)
    by5 = {c["id"]: c for c in json.loads(out)["checks"]}
    check("L2.doctor.tamper", "ees doctor: sandbox dimatikan = FAIL", rc == 1 and by5["proj.guardrails"]["status"] == "FAIL", by5.get("proj.guardrails"), True)
    open(sp, "w").write(orig)
    gp = os.path.join(proj, ".claude", "hooks", "ees_guard.py")
    gorig = open(gp).read()
    open(gp, "w").write(gorig.replace('return "force push or remote delete"', "return None"))
    rc, out, _ = sh(EES + ["doctor", proj, "--json"], env=e)
    by6 = {c["id"]: c for c in json.loads(out)["checks"]}
    check("L2.doctor.hookedit", "ees doctor: hook yang diubah terdeteksi (hash) dan selftest gagal", rc == 1 and by6["proj.hooks_intact"]["status"] == "WARN" and by6["proj.selftest"]["status"] == "FAIL",
          "%s %s" % (by6.get("proj.hooks_intact"), by6.get("proj.selftest")), True)
    rc, out, _ = sh(EES + ["init", proj, "--force"], env=e)
    rc2, out2, _ = sh(EES + ["selftest", proj], env=e)
    check("L2.init.repair", "ees init --force memulihkan hook yang diubah", rc == 0 and rc2 == 0 and open(gp).read() == gorig, out[-200:] + out2[-200:], True)

    ex = os.path.join(home, "work", "existing")
    os.makedirs(os.path.join(ex, ".claude"))
    user_settings = {"permissions": {"allow": ["Bash(make *)"], "deny": ["Read(./private/**)"], "defaultMode": "bypassPermissions"},
                     "sandbox": {"enabled": False, "network": {"allowedDomains": ["example.org"]}},
                     "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"}]}]}, "model": "opus"}
    open(os.path.join(ex, ".claude", "settings.json"), "w").write(json.dumps(user_settings))
    open(os.path.join(ex, "CLAUDE.md"), "w").write("# My rules\nKeep it.\n")
    open(os.path.join(ex, ".gitignore"), "w").write("mine.log\n")
    open(os.path.join(ex, ".mcp.json"), "w").write('{"mcpServers":{"mine":{"command":"x"}}}')
    open(os.path.join(ex, "README.md"), "w").write("mine\n")
    rc, out, err = sh(EES + ["init", ex], env=e)
    m = json.load(open(os.path.join(ex, ".claude", "settings.json")))
    p, sb = m["permissions"], m["sandbox"]
    cmds = json.dumps(m["hooks"])
    ok = (rc == 0 and "Bash(make *)" in p["allow"] and "Read(./private/**)" in p["deny"] and "Bash(sudo *)" in p["deny"] and sb["enabled"] is True
          and sb["failIfUnavailable"] is True and sb["allowUnsandboxedCommands"] is False and "example.org" in sb["network"]["allowedDomains"]
          and "github.com" in sb["network"]["allowedDomains"] and "echo mine" in cmds and "guard.sh bash" in cmds and "guard.sh files" in cmds
          and m.get("model") == "opus" and p["defaultMode"] != "bypassPermissions" and p["disableBypassPermissionsMode"] == "disable")
    check("L2.init.merge", "ees init di proyek lama: aturan user dipertahankan, kunci keamanan kit menang", ok, json.dumps(m)[:500], True)
    bdir = os.path.join(ex, ".ees", "backup")
    bfiles = [os.path.join(b, f) for b, _, fs in os.walk(bdir) for f in fs] if os.path.isdir(bdir) else []
    check("L2.init.backup", "ees init: setting asli dicadangkan sebelum digabung", any(f.endswith("settings.json") for f in bfiles) and
          any(json.load(open(f)) == user_settings for f in bfiles if f.endswith("settings.json")), bfiles)
    keep = open(os.path.join(ex, "CLAUDE.md")).read() == "# My rules\nKeep it.\n" and os.path.isfile(os.path.join(ex, "CLAUDE.md.ees-new")) and "@AGENTS.md" in out
    check("L2.init.nooverwrite", "ees init: CLAUDE.md milik user tidak ditimpa, versi kit jadi .ees-new, user diberi tahu", keep, out[-400:], True)
    gi = open(os.path.join(ex, ".gitignore")).read()
    mc = json.load(open(os.path.join(ex, ".mcp.json")))
    check("L2.init.gitignore_mcp", "ees init: .gitignore ditambah tanpa menghapus baris user; .mcp.json user utuh", gi.startswith("mine.log") and ".env" in gi and "mine" in mc["mcpServers"], gi[:100])
    before = {f: open(os.path.join(b, f), "rb").read() for b, _, fs in os.walk(ex) for f in fs if ".ees" not in b}
    nb = len(bfiles)
    rc, out, _ = sh(EES + ["init", ex], env=e)
    after = {f: open(os.path.join(b, f), "rb").read() for b, _, fs in os.walk(ex) for f in fs if ".ees" not in b}
    nb2 = len([1 for b, _, fs in os.walk(bdir) for f in fs])
    check("L2.init.idempotent", "ees init dua kali: tidak ada perubahan dan tidak ada cadangan baru", rc == 0 and before == after and nb == nb2, "backup %s -> %s" % (nb, nb2))
    badj = os.path.join(home, "work", "badjson")
    os.makedirs(os.path.join(badj, ".claude"))
    open(os.path.join(badj, ".claude", "settings.json"), "w").write("{ not json")
    rc, out, err = sh(EES + ["init", badj], env=e)
    check("L2.init.badjson", "ees init: settings.json rusak tidak ditimpa, pesan jelas", rc != 0 and "bukan JSON valid" in (out + err) and open(os.path.join(badj, ".claude", "settings.json")).read() == "{ not json", err)
    rc, out, _ = sh(EES + ["doctor", ex, "--json"], env=e)
    by7 = {c["id"]: c for c in json.loads(out)["checks"]}
    check("L2.doctor.pending", "ees doctor: CLAUDE.md tanpa @AGENTS.md dan .ees-new yang tertunda jadi WARN", by7["proj.claude_md"]["status"] == "WARN" and by7.get("proj.pending", {}).get("status") == "WARN", by7.get("proj.claude_md"))

    root2 = os.path.join(TMP, "root2")
    for d in ("bin", "lib", "kit", "tests/fixtures", "addons"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(root2, d), ignore=shutil.ignore_patterns("__pycache__"))
    open(os.path.join(root2, "VERSION"), "w").write("9.9.9\n")
    rule = os.path.join(root2, "kit", ".claude", "hooks", "guard.sh")
    open(rule, "a").write("# kit v9 change\n")
    open(os.path.join(root2, "kit", "NEWFILE.md"), "w").write("new in v9\n")
    open(os.path.join(root2, "kit", "AGENTS.md"), "a").write("\nv9 template change\n")
    up = os.path.join(home, "work", "upd")
    sh(EES + ["new", up], env=e)
    cm = os.path.join(up, ".claude", "hooks", "ees_guard.py")
    open(cm, "a").write("# user edit\n")
    open(os.path.join(root2, "kit", ".claude", "hooks", "ees_guard.py"), "a").write("# kit v9 guard change\n")
    agb = open(os.path.join(up, "AGENTS.md")).read()
    ees2 = [sys.executable, os.path.join(root2, "bin", "ees")]
    rc, out, err = sh(ees2 + ["update", up], env=e)
    man2 = json.load(open(os.path.join(up, ".ees", "manifest.json")))
    ok = (rc == 0 and "# kit v9 change" in open(os.path.join(up, ".claude", "hooks", "guard.sh")).read() and os.path.isfile(os.path.join(up, "NEWFILE.md"))
          and open(cm).read().endswith("# user edit\n") and os.path.isfile(cm + ".ees-new") and open(os.path.join(up, "AGENTS.md")).read() == agb
          and man2["kit_version"] == "9.9.9")
    check("L2.update", "ees update: file kit yang utuh diperbarui, file yang diubah user dibiarkan (+.ees-new), AGENTS.md tidak disentuh", ok, out[-500:] + err[-200:], True)
    rc, out, err = sh(EES + ["update", os.path.join(home, "work")], env=e)
    check("L2.update.nomanifest", "ees update di folder tanpa kit: ditolak dengan pesan jelas", rc != 0 and "manifest" in err, err)

    rc, _, err = sh(EES + ["uninstall", proj], env=e)
    check("L2.uninstall.confirm", "ees uninstall tanpa --yes: tidak menghapus apa pun", rc == 2 and os.path.isfile(os.path.join(proj, ".claude", "settings.json")), err)
    open(os.path.join(proj, "src.txt"), "w").write("my work\n")
    open(os.path.join(proj, "CLAUDE.md"), "a").write("\nmy note\n")
    rc, out, _ = sh(EES + ["uninstall", proj, "--yes"], env=e)
    left = sorted(f for f in os.listdir(proj) if f != ".git")
    check("L2.uninstall.clean", "ees uninstall --yes: file kit hilang, file user dan file yang diubah tetap ada", rc == 0 and "src.txt" in left and "CLAUDE.md" in left
          and not os.path.exists(os.path.join(proj, ".claude", "hooks")) and not os.path.exists(os.path.join(proj, "AGENTS.md"))
          and not os.path.exists(os.path.join(proj, ".ees", "manifest.json")), "%s %s" % (left, out[-300:]), True)
    rc, out, _ = sh(EES + ["uninstall", ex, "--yes"], env=e)
    back = json.load(open(os.path.join(ex, ".claude", "settings.json")))
    check("L2.uninstall.restore", "ees uninstall di proyek lama: settings.json, .gitignore dan .mcp.json kembali seperti semula", rc == 0 and back == user_settings
          and open(os.path.join(ex, ".gitignore")).read() == "mine.log\n" and open(os.path.join(ex, "README.md")).read() == "mine\n"
          and not os.path.exists(os.path.join(ex, "CLAUDE.md.ees-new")), json.dumps(back)[:300], True)

    rc, out, _ = sh(EES + ["add", "--list"], env=e)
    names = [f[:-3] for f in os.listdir(os.path.join(ROOT, "addons")) if f.endswith(".sh")]
    check("L2.add.list", "ees add --list menampilkan semua add-on yang ada skripnya (%d)" % len(names), rc == 0 and all((" %s " % n) in out or ("  %s" % n) in out for n in names), out)
    rc, out, err = sh(EES + ["add", "tidak-ada"], env=e)
    check("L2.add.unknown", "ees add <tidak dikenal>: ditolak", rc != 0 and "tidak dikenal" in err, err)
    rc, out, err = sh(EES + ["add", "node"], env=e)
    rec = os.path.join(home, ".ees", "install.json")
    check("L2.add.node", "ees add node: Node yang cocok dipakai apa adanya dan tercatat", rc == 0 and os.path.isfile(rec) and "node" in json.load(open(rec)).get("addons", []), out + err)
    rp = os.path.join(home, "work", "reproj")
    sh(EES + ["new", rp], env=e)
    rc, out, err = sh(EES + ["re", "-p", "halo"], env=e, cwd=rp)
    check("L2.re", "ees re: Claude Code dibuka dengan --mcp-config re/mcp.re.json", rc == 0 and "STUB_CLAUDE_ARGS --mcp-config" in out and "re/mcp.re.json -p halo" in out, out + err)
    rc, out, err = sh(EES + ["re"], env=e, cwd=home)
    check("L2.re.noproject", "ees re di luar proyek: pesan jelas", rc != 0 and "mcp.re.json" in err, err)

    lib = ". %s/lib/common.sh; " % ROOT
    table = [("v22.23.4", 0), ("v22.23.3", 1), ("v22.30.0", 0), ("v23.5.0", 1), ("v24.22.1", 0), ("v24.22.0", 1), ("v24.23.0", 0), ("v25.1.0", 1),
             ("v26.12.1", 0), ("v26.12.0", 1), ("v26.14.0", 0), ("v28.0.0", 0), ("v18.19.1", 1), ("v20.20.2", 1), ("", 1), ("garbage", 1)]
    bad = []
    for v, want in table:
        rc, _, _ = sh(["bash", "-c", lib + 'node_version_ok "$1"', "x", v])
        if (rc != 0) != (want != 0):
            bad.append("%s rc=%s" % (v, rc))
    check("L2.lib.node_range", "Rentang versi Node untuk REA dihitung benar (%d kasus)" % len(table), not bad, bad)
    bad = []
    for a, b, want in [("2.1.331", "2.1.314", 0), ("2.1.314", "2.1.314", 0), ("2.1.99", "2.1.314", 1), ("2.2.0", "2.1.314", 0), ("", "2.1.314", 1), ("1.9.9", "2.1.314", 1)]:
        rc, _, _ = sh(["bash", "-c", lib + 'ver_ge "$1" "$2"', "x", a, b])
        if (rc != 0) != (want != 0):
            bad.append("%s>=%s rc=%s" % (a, b, rc))
    check("L2.lib.ver_ge", "Perbandingan versi benar", not bad, bad)

    inst = ["bash", os.path.join(ROOT, "install.sh")]
    ih = new_home("inst")
    ie = env_for(ih, st)
    rc, out, _ = sh(inst + ["--help"], env=ie)
    check("L2.inst.help", "install.sh --help", rc == 0 and "--profile" in out, out)
    rc, out, _ = sh(inst + ["--dry-run", "--profile", "max", "--with", "native"], env=ie)
    left = [f for f in os.listdir(ih) if f != ".gitconfig"]
    check("L2.inst.dryrun", "install.sh --dry-run: rencana tampil, tidak ada file yang dibuat", rc == 0 and "dry-run" in out and not left, "%s %s" % (left, out[-200:]), True)
    rcs = [sh(inst + a, env=ie)[0] for a in (["--bogus"], ["--profile", "ultra"], ["--with", "nope"])]
    check("L2.inst.badargs", "install.sh: opsi, profil dan add-on yang salah ditolak (rc 2)", rcs == [2, 2, 2], rcs)
    rc, out, err = sh(inst + ["--profile", "min", "--no-apt"], env=ie, inp="")
    check("L2.inst.noprompt", "install.sh tanpa --yes dan tanpa terminal: berhenti, tidak menggantung", rc == 1 and not os.path.exists(os.path.join(ih, ".local")), out[-200:])
    rc, out, err = sh(inst + ["--yes", "--profile", "min", "--no-apt"], env=ie)
    link = os.path.join(ih, ".local", "bin", "ees")
    brc = open(os.path.join(ih, ".bashrc")).read() if os.path.isfile(os.path.join(ih, ".bashrc")) else ""
    rec = os.path.join(ih, ".ees", "install.json")
    ok = rc == 0 and os.path.islink(link) and brc.count(">>> EES Fable MAX >>>") == 1 and os.path.isfile(rec) and "-> SIAP" in out
    check("L2.inst.min", "install.sh --yes --profile min (claude dan bwrap stub): ees terpasang, PATH diset, doctor SIAP", ok, "rc=%s %s" % (rc, (out + err)[-500:]), True)
    j = json.load(open(rec)) if os.path.isfile(rec) else {}
    check("L2.inst.record", "install.json mencatat versi, sumber, profil dan versi Claude", j.get("version") == ver and j.get("src") == ROOT and j.get("profile") == "min" and j.get("claude") == "2.1.331", j)
    rc, out, _ = sh([link, "version"], env=ie)
    check("L2.inst.link", "~/.local/bin/ees bisa dijalankan", rc == 0 and ver in out, out)
    rc, out, _ = sh(inst + ["--yes", "--profile", "std", "--no-apt"], env=dict(ie, EES_DRY_RUN="0"))
    brc2 = open(os.path.join(ih, ".bashrc")).read()
    j2 = json.load(open(rec))
    ok = brc2.count(">>> EES Fable MAX >>>") == 1 and j2.get("profile") == "std" and "node" in j2.get("addons", [])
    check("L2.inst.idempotent", "install.sh dijalankan lagi: blok PATH tetap satu, add-on node tercatat", ok, "rc=%s %s" % (rc, out[-300:]))
    logs = os.listdir(os.path.join(ih, ".ees", "logs")) if os.path.isdir(os.path.join(ih, ".ees", "logs")) else []
    check("L2.inst.log", "install.sh menulis log per run", len(logs) >= 2, logs)
    oh = new_home("instold")
    rc, out, _ = sh(inst + ["--yes", "--profile", "min", "--no-apt", "--no-claude"], env=env_for(oh, stubs("old2", claude="2.0.14")))
    check("L2.inst.notready", "install.sh dengan Claude Code lama dan --no-claude: selesai dengan rc 3 dan daftar FAIL", rc == 3 and "[FAIL]" in out, "rc=%s %s" % (rc, out[-300:]))
    rc, out, _ = sh(inst + ["--uninstall"], env=ie)
    brc3 = open(os.path.join(ih, ".bashrc")).read()
    check("L2.inst.uninstall", "install.sh --uninstall: blok PATH, link dan catatan hilang", rc == 0 and "EES Fable MAX" not in brc3 and not os.path.lexists(link) and not os.path.exists(rec), brc3[-200:], True)
