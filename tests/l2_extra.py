"""L2 extra: regressions found by the first CI run."""
import json
import os

from common import EES, ROOT, check, env_for, new_home, sh, stubs


def l2x():
    st = stubs("x")
    home = new_home("x")
    e = env_for(home, st)
    os.makedirs(os.path.join(home, ".claude"))
    open(os.path.join(home, ".claude", "settings.json"), "w").write("{}")
    rc, out, _ = sh(EES + ["doctor", home, "--json"], env=e)
    d = json.loads(out) if out.strip().startswith("{") else {"checks": []}
    ids = {c["id"]: c["status"] for c in d["checks"]}
    check("L2.doctor.home", "ees doctor di home yang punya ~/.claude/settings.json: bukan proyek, tidak FAIL", rc == 0 and ids.get("proj.none") == "INFO"
          and "proj.guardrails" not in ids, "rc=%s %s" % (rc, {k: v for k, v in ids.items() if k.startswith("proj.")}), True)
    rc, out, err = sh(["bash", os.path.join(ROOT, "install.sh"), "--yes", "--profile", "min", "--no-apt"], env=e)
    check("L2.inst.home_settings", "install.sh di home yang sudah punya ~/.claude/settings.json: doctor akhir SIAP", rc == 0 and "-> SIAP" in out, "rc=%s %s" % (rc, (out + err)[-300:]), True)
    p = os.path.join(home, "own")
    os.makedirs(p)
    kit_ignore = open(os.path.join(ROOT, "kit", "dot-gitignore")).read()
    open(os.path.join(p, ".gitignore"), "w").write(kit_ignore)
    open(os.path.join(p, ".mcp.json"), "w").write('{"mcpServers": {"mine": {"command": "x"}}}')
    sh(EES + ["init", p], env=e)
    rc, out, _ = sh(EES + ["uninstall", p, "--yes"], env=e)
    keep = os.path.isfile(os.path.join(p, ".gitignore")) and open(os.path.join(p, ".gitignore")).read() == kit_ignore \
        and os.path.isfile(os.path.join(p, ".mcp.json")) and "mine" in open(os.path.join(p, ".mcp.json")).read()
    check("L2.uninstall.keeps_own", "ees uninstall: .gitignore dan .mcp.json milik user yang tidak diubah kit tidak ikut terhapus", rc == 0 and keep, out[-300:], True)
    n = os.path.join(home, "fresh")
    sh(EES + ["new", n], env=e)
    mcp = os.path.join(n, ".mcp.json")
    gi = open(os.path.join(n, ".gitignore")).read()
    check("L2.new.sandbox_names", "ees new: .mcp.json kosong ada dan nama penanda sandbox diabaikan git", os.path.isfile(mcp) and json.load(open(mcp)) == {"mcpServers": {}}
          and all(x in gi.split("\n") for x in (".bashrc", ".gitconfig", ".gitmodules", ".ripgreprc")), gi[-200:])
    sh(EES + ["uninstall", n, "--yes"], env=e)
    check("L2.uninstall.removes_kit_mcp", "ees uninstall: .mcp.json dan .gitignore buatan kit ikut dilepas", not os.path.exists(mcp) and not os.path.exists(os.path.join(n, ".gitignore")), os.listdir(n))
