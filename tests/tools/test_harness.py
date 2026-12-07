import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from eesx import harness  # noqa: E402

KIT = os.path.join(ROOT, "kit")


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        shutil.copytree(os.path.join(KIT, ".claude"), os.path.join(self.tmp, ".claude"))
        for name in ("AGENTS.md", "CLAUDE.md"):
            shutil.copy(os.path.join(KIT, name), os.path.join(self.tmp, name))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def tree(self):
        out = {}
        for root, dirs, names in os.walk(self.tmp):
            for d in dirs:
                out[os.path.relpath(os.path.join(root, d), self.tmp) + "/"] = "dir"
            for name in names:
                p = os.path.join(root, name)
                with open(p, "rb") as f:
                    out[os.path.relpath(p, self.tmp)] = hashlib.sha256(f.read()).hexdigest()
        return out

    def call(self, *args):
        return harness.main(list(args) + ["--project", self.tmp, "--json"], ROOT)

    def load(self, rel):
        with open(os.path.join(self.tmp, rel), encoding="utf-8") as f:
            return json.load(f)

    def put(self, rel, text):
        path = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def status(self):
        return {r["id"]: r for r in harness.status(self.tmp)}

    def test_list_and_status_report_the_base(self):
        self.assertEqual(harness.main(["list", "--json"], ROOT), 0)
        self.assertEqual(self.call("status"), 0)
        st = self.status()
        self.assertEqual(set(st), set(harness.IDS))
        self.assertTrue(st["claude"]["added"])
        self.assertEqual(st["claude"]["guard"], "hook")
        self.assertGreaterEqual(st["claude"]["skill_count"], 23)
        self.assertIn("through the Claude hooks", st["cursor"]["guard"])
        self.assertIn("through the Claude hooks", st["copilot"]["guard"])
        self.assertTrue(st["codex"]["guard"].startswith("none"))
        self.assertEqual(st["codex"]["skill_count"], 0)

    def test_add_then_remove_restores_the_tree_for_every_harness(self):
        before = self.tree()
        for hid in harness.IDS:
            self.assertEqual(self.call("add", hid), 0, hid)
            self.assertEqual(self.call("remove", hid), 0, hid)
            self.assertEqual(before, self.tree(), hid)

    def test_add_all_then_remove_all_restores_the_tree(self):
        before = self.tree()
        self.assertEqual(self.call("add", "all"), 0)
        st = self.status()
        for hid in ("cursor", "copilot", "opencode", "codex", "gemini"):
            self.assertTrue(st[hid]["added"], hid)
            self.assertFalse(st[hid]["guard"].startswith("none"), hid)
        self.assertEqual(st["codex"]["skill_count"], st["claude"]["skill_count"])
        self.assertEqual(self.call("remove", "all"), 0)
        self.assertEqual(before, self.tree())

    def test_add_twice_changes_nothing(self):
        self.assertEqual(self.call("add", "codex"), 0)
        first = self.tree()
        self.assertEqual(self.call("add", "codex"), 0)
        self.assertEqual(first, self.tree())

    def test_dry_run_writes_nothing(self):
        before = self.tree()
        self.assertEqual(self.call("add", "codex", "--dry-run"), 0)
        self.assertEqual(self.call("add", "all", "--dry-run"), 0)
        self.assertEqual(before, self.tree())

    def test_shared_skill_copies_stay_while_one_user_is_left(self):
        self.assertEqual(self.call("add", "codex"), 0)
        self.assertEqual(self.call("add", "gemini"), 0)
        self.assertEqual(self.call("remove", "codex"), 0)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, ".agents", "skills", "ees-start", "SKILL.md")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".codex")))
        self.assertEqual(self.call("remove", "gemini"), 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".agents")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".ees", "harness.json")))

    def test_merge_keeps_user_keys_and_remove_restores_the_exact_bytes(self):
        original = '{"custom":{"keep":true},"context":{"fileName":["OLD.md"]}}\n'
        path = self.put(".gemini/settings.json", original)
        self.assertEqual(self.call("add", "gemini"), 0)
        data = self.load(".gemini/settings.json")
        self.assertTrue(data["custom"]["keep"])
        self.assertEqual(data["context"]["fileName"], ["OLD.md", "AGENTS.md"])
        self.assertEqual(self.call("remove", "gemini"), 0)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), original)

    def test_remove_keeps_changes_the_user_made_after_add(self):
        self.put(".gemini/settings.json", '{"custom": 1}\n')
        self.assertEqual(self.call("add", "gemini"), 0)
        data = self.load(".gemini/settings.json")
        data["later"] = {"mine": True}
        self.put(".gemini/settings.json", json.dumps(data))
        self.assertEqual(self.call("remove", "gemini"), 0)
        self.assertEqual(self.load(".gemini/settings.json"), {"custom": 1, "later": {"mine": True}})

    def test_config_shapes_match_each_harness(self):
        self.assertEqual(self.call("add", "all"), 0)
        cmd = harness.hook_command()
        cursor = self.load(".cursor/hooks.json")
        self.assertEqual(cursor["version"], 1)
        self.assertEqual(cursor["hooks"]["beforeShellExecution"], [{"command": cmd}])
        copilot = self.load(".github/hooks/ees-guard.json")
        self.assertEqual(copilot["version"], 1)
        self.assertEqual(copilot["hooks"]["preToolUse"], [{"type": "command", "bash": cmd, "timeoutSec": 30}])
        codex = self.load(".codex/hooks.json")["hooks"]["PreToolUse"]
        self.assertEqual([g["matcher"] for g in codex], ["Bash", "apply_patch", "Edit|Write"])
        for g in codex:
            self.assertEqual(g["hooks"], [{"type": "command", "command": cmd}])
        gemini = self.load(".gemini/settings.json")
        groups = gemini["hooks"]["BeforeTool"]
        self.assertEqual(groups[0]["matcher"], "run_shell_command")
        self.assertIn("replace", groups[1]["matcher"].split("|"))
        self.assertIn("write_file", groups[1]["matcher"].split("|"))
        for g in groups:
            hook = g["hooks"][0]
            self.assertEqual(hook["type"], "command")
            self.assertEqual(hook["timeout"], 30000)
            self.assertTrue(hook["name"].startswith("ees-guard"))
        self.assertEqual(gemini["context"]["fileName"], ["AGENTS.md", "GEMINI.md"])
        rules = self.load("opencode.jsonc")["permissions"]
        self.assertIn({"action": "shell", "resource": "sudo *", "effect": "deny"}, rules)
        self.assertTrue(all(r["effect"] == "deny" for r in rules))
        self.assertEqual({r["action"] for r in rules}, {"shell", "read", "edit"})

    def test_skill_copy_reduces_frontmatter_and_keeps_the_human_gate(self):
        self.put(".claude/skills/human-gate/SKILL.md",
                 "---\nname: human-gate\ndescription: Ask first: then act\ndisable-model-invocation: true\n"
                 "context: fork\n---\nBody uses $ARGUMENTS here.\n")
        self.put(".claude/skills/human-gate/ref/notes.md", "extra file\n")
        self.assertEqual(self.call("add", "codex"), 0)
        base = os.path.join(self.tmp, ".agents", "skills", "human-gate")
        with open(os.path.join(base, "SKILL.md"), encoding="utf-8") as f:
            text = f.read()
        head, body = text.split("---", 2)[1].strip(), text.split("---", 2)[2]
        self.assertEqual(head, 'name: human-gate\ndescription: "Ask first: then act"')
        self.assertIn("Human gate: run this skill only when the user asks for it by name.", body)
        self.assertIn("separate sub-agent", body)
        self.assertIn("Body uses the user's request here.", body)
        self.assertNotIn("$ARGUMENTS", body)
        with open(os.path.join(base, "agents", "openai.yaml"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "policy:\n  allow_implicit_invocation: false\n")
        self.assertTrue(os.path.isfile(os.path.join(base, "ref", "notes.md")))
        with open(os.path.join(self.tmp, ".agents", "skills", "ees-start", "SKILL.md"), encoding="utf-8") as f:
            start = f.read()
        self.assertEqual(sorted(k.split(":")[0] for k in start.split("---", 2)[1].strip().splitlines()),
                         ["description", "name"])

    def test_every_kit_skill_is_copied_with_a_valid_name(self):
        self.assertEqual(self.call("add", "agents"), 0)
        src = sorted(os.listdir(os.path.join(self.tmp, ".claude", "skills")))
        dst = sorted(os.listdir(os.path.join(self.tmp, ".agents", "skills")))
        self.assertEqual(src, dst)
        for name in dst:
            with open(os.path.join(self.tmp, ".agents", "skills", name, "SKILL.md"), encoding="utf-8") as f:
                text = f.read()
            self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
            self.assertIn("\nname: %s\n" % name, text)
            self.assertNotIn("disable-model-invocation", text.split("---", 2)[1])

    def test_a_different_existing_skill_stops_add_before_anything_is_written(self):
        self.put(".agents/skills/ees-start/SKILL.md", "---\nname: ees-start\ndescription: mine\n---\nMy own.\n")
        before = self.tree()
        self.assertEqual(self.call("add", "codex"), 1)
        self.assertEqual(before, self.tree())

    def test_opencode_file_with_comments_is_left_alone(self):
        original = '{\n  // my settings\n  "model": "x",\n}\n'
        path = self.put("opencode.jsonc", original)
        self.assertEqual(self.call("add", "opencode"), 0)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), original)
        side = self.load(".ees/opencode.jsonc.ees-rules.json")
        self.assertTrue(side["permissions"])
        self.assertEqual(self.call("remove", "opencode"), 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".ees")))

    def test_opencode_uses_an_existing_plain_json_file(self):
        self.put("opencode.json", '{"model": "x"}\n')
        self.assertEqual(self.call("add", "opencode"), 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "opencode.jsonc")))
        data = self.load("opencode.json")
        self.assertEqual(data["model"], "x")
        self.assertTrue(data["permissions"])

    def test_sync_refreshes_copies_after_the_kit_changed(self):
        self.assertEqual(self.call("add", "codex"), 0)
        src = os.path.join(self.tmp, ".claude", "skills", "verify", "SKILL.md")
        with open(src, "a", encoding="utf-8") as f:
            f.write("\nNew line from an update.\n")
        self.assertEqual(self.call("sync"), 0)
        with open(os.path.join(self.tmp, ".agents", "skills", "verify", "SKILL.md"), encoding="utf-8") as f:
            self.assertIn("New line from an update.", f.read())
        self.assertTrue(self.status()["codex"]["added"])

    def payload(self, rel, command, cwd):
        if rel.startswith(".codex"):
            return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}
        if rel.startswith(".gemini"):
            return {"tool_name": "run_shell_command", "tool_input": {"command": command}}
        if rel.startswith(".cursor"):
            return {"hook_event_name": "beforeShellExecution", "command": command, "cwd": cwd,
                    "workspace_roots": [self.tmp]}
        return {"toolName": "bash", "toolArgs": json.dumps({"command": command})}

    def commands(self):
        out = []
        for rel, keys, field in ((".codex/hooks.json", ["hooks", "PreToolUse"], "command"),
                                 (".gemini/settings.json", ["hooks", "BeforeTool"], "command"),
                                 (".cursor/hooks.json", ["hooks", "beforeShellExecution"], "command"),
                                 (".github/hooks/ees-guard.json", ["hooks", "preToolUse"], "bash")):
            value = self.load(rel)
            for key in keys:
                value = value[key]
            hook = value[0]
            out.append((rel, hook["hooks"][0]["command"] if "hooks" in hook else hook[field]))
        return out

    def run_hook(self, cmd, payload, cwd):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "GEMINI_PROJECT_DIR")}
        return subprocess.run(["bash", "-c", cmd], input=json.dumps(payload).encode(), cwd=cwd, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_generated_hooks_block_and_allow_from_a_subfolder(self):
        self.assertEqual(self.call("add", "all"), 0)
        sub = os.path.join(self.tmp, "deep", "folder")
        os.makedirs(sub)
        for rel, cmd in self.commands():
            self.assertTrue(cmd.endswith("|| exit 2"), rel)
            for command, expected in (("rm -rf /", 2), ("sudo apt install x", 2), ("cat .env", 2),
                                      ("ls -la", 0), ("python3 -m pytest -q", 0)):
                proc = self.run_hook(cmd, self.payload(rel, command, sub), sub)
                self.assertEqual(proc.returncode, expected, (rel, command, proc.stderr.decode()))
                if expected == 0:
                    self.assertEqual(proc.stdout, b"", (rel, command))

    def test_generated_hooks_fail_closed_without_the_guard(self):
        self.assertEqual(self.call("add", "all"), 0)
        cmds = self.commands()
        os.remove(os.path.join(self.tmp, ".claude", "hooks", "guard.sh"))
        for rel, cmd in cmds:
            proc = self.run_hook(cmd, self.payload(rel, "ls", self.tmp), self.tmp)
            self.assertEqual(proc.returncode, 2, rel)
        outside = os.path.realpath(tempfile.mkdtemp())
        try:
            proc = self.run_hook(cmds[0][1], self.payload(cmds[0][0], "ls", outside), outside)
            self.assertEqual(proc.returncode, 2)
        finally:
            shutil.rmtree(outside, ignore_errors=True)

    def test_paths_outside_the_project_are_refused(self):
        with self.assertRaises(ValueError):
            harness._path(self.tmp, "../x")
        with self.assertRaises(ValueError):
            harness._path(self.tmp, "/etc/passwd")
        self.assertEqual(harness.main(["status", "--project", os.path.join(self.tmp, "missing")], ROOT), 1)


if __name__ == "__main__":
    unittest.main()
