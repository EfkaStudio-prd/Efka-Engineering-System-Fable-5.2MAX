"""L2: the ees CLI, the installer and the doctor with other coding agents (harness adapters). Offline, stub tools."""
import json
import os

from common import EES, ROOT, check, env_for, new_home, sh, stubs


def _doctor(path, env):
    rc, out, _ = sh(EES + ["doctor", path, "--json"], env=env)
    try:
        return rc, {c["id"]: c["status"] for c in json.loads(out)["checks"]}
    except (ValueError, KeyError):
        return rc, {}


def l2h():
    st = stubs("h")
    home = new_home("h")
    e = env_for(home, st)
    p = os.path.join(home, "multi")

    def has(*rel):
        return os.path.exists(os.path.join(p, *rel))

    rc, out, err = sh(EES + ["new", p, "--no-git", "--harness", "codex,cursor"], env=e)
    ok = rc == 0 and has(".codex", "hooks.json") and has(".cursor", "hooks.json") and has(".agents", "skills", "ees-start", "SKILL.md")
    check("L2.harness.new", "ees new --harness codex,cursor: adapter langsung terpasang di proyek baru", ok, "rc=%s %s" % (rc, (out + err)[-300:]), True)
    rc, out, _ = sh(EES + ["harness", "status", "--project", p, "--json"], env=e)
    try:
        rows = {r["id"]: r for r in json.loads(out)["harnesses"]}
    except (ValueError, KeyError):
        rows = {}
    ok = bool(rows) and rows["codex"]["added"] and rows["codex"]["guard"].startswith("hook") and rows["cursor"]["guard"].startswith("hook") \
        and not rows["gemini"]["added"] and rows["codex"]["skill_count"] == rows["claude"]["skill_count"] >= 23
    check("L2.harness.status", "ees harness status: codex dan cursor tercatat dengan guard hook, gemini belum, jumlah skill sama", ok, out[-300:])
    if has(".agents", "skills", "verify", "SKILL.md"):
        os.remove(os.path.join(p, ".agents", "skills", "verify", "SKILL.md"))
    rc, out, _ = sh(EES + ["update", p], env=e)
    check("L2.harness.update", "ees update: adapter harness ikut disegarkan (salinan skill yang hilang kembali)",
          rc == 0 and has(".agents", "skills", "verify", "SKILL.md") and "harness" in out, "rc=%s %s" % (rc, out[-300:]))
    rc, ids = _doctor(p, e)
    check("L2.harness.doctor", "ees doctor: adapter harness proyek dilaporkan dengan tingkat guard-nya", ids.get("proj.harness") == "PASS", "%s" % ids.get("proj.harness"))
    rc, out, _ = sh(EES + ["uninstall", p, "--yes"], env=e)
    left = [x for x in (".agents", ".codex", ".cursor", os.path.join(".claude", "hooks"), os.path.join(".ees", "harness.json")) if has(x)]
    check("L2.harness.uninstall", "ees uninstall: adapter harness ikut dilepas, tidak ada sisa", rc == 0 and not left, "rc=%s sisa=%s %s" % (rc, left, out[-200:]), True)

    os.makedirs(os.path.join(home, ".ees"), exist_ok=True)
    with open(os.path.join(home, ".ees", "install.json"), "w") as f:
        json.dump({"harness": "gemini"}, f)
    q = os.path.join(home, "dflt")
    os.makedirs(q)
    rc, out, err = sh(EES + ["init", q], env=e)
    ok = rc == 0 and os.path.isfile(os.path.join(q, ".gemini", "settings.json")) and os.path.isdir(os.path.join(q, ".agents", "skills"))
    check("L2.harness.default", "ees init: harness yang dipilih saat instalasi dipasang otomatis di proyek", ok, "rc=%s %s" % (rc, (out + err)[-300:]))

    before = open(os.path.join(home, ".ees", "install.json")).read()
    rc, out, err = sh(["bash", os.path.join(ROOT, "install.sh"), "--dry-run", "--no-apt", "--profile", "min", "--harness", "codex,gemini"], env=e)
    ok = rc == 0 and "Harness" in out and "codex" in out and "gemini" in out and "npm install" in out \
        and open(os.path.join(home, ".ees", "install.json")).read() == before
    check("L2.inst.harness_plan", "install.sh --harness codex,gemini --dry-run: rencana menyebut harness dan add-on, tidak mengubah apa pun", ok, "rc=%s %s" % (rc, (out + err)[-400:]))
    rc, out, err = sh(["bash", os.path.join(ROOT, "install.sh"), "--dry-run", "--no-apt", "--harness", "bogus"], env=e)
    check("L2.inst.harness_unknown", "install.sh --harness dengan nama tak dikenal ditolak dengan exit 2", rc == 2, "rc=%s %s" % (rc, (out + err)[-200:]))

    st2 = stubs("h2", claude="")
    home2 = new_home("h2")
    e2 = env_for(home2, st2)
    os.makedirs(os.path.join(home2, ".ees"), exist_ok=True)
    with open(os.path.join(home2, ".ees", "install.json"), "w") as f:
        json.dump({"harness": "codex"}, f)
    rc, ids = _doctor(home2, e2)
    check("L2.doctor.other_harness", "ees doctor tanpa Claude Code tetapi dengan harness lain terpilih: Claude jadi INFO, bukan FAIL",
          ids.get("sys.claude") == "INFO", "sys.claude=%s" % ids.get("sys.claude"))
    os.remove(os.path.join(home2, ".ees", "install.json"))
    rc, ids = _doctor(home2, e2)
    check("L2.doctor.no_harness", "ees doctor tanpa Claude Code dan tanpa harness lain: tetap FAIL", ids.get("sys.claude") == "FAIL", "sys.claude=%s" % ids.get("sys.claude"))
