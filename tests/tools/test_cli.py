import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _lib in (os.path.join(HERE, "..", "..", "lib"),):
    if os.path.isdir(os.path.join(_lib, "eesx")) and _lib not in sys.path:
        sys.path.insert(0, _lib)


def load(name):
    for base in (HERE, os.path.join(HERE, "..", "..", "lib", "eesx")):
        p = os.path.join(base, name + ".py")
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location("eesx_" + name, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise ImportError(name)


import contextlib
import io
import json
import subprocess

from eesx import cli


ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BIN = os.path.join(ROOT, "bin", "ees")


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = self.tmp.name

    def write(self, name, text):
        path = os.path.join(self.work, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        return path

    def run_cli(self, args, root=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(args, root or ROOT)
        return code, out.getvalue(), err.getvalue()

    def run_bin(self, args):
        return subprocess.run([sys.executable, BIN] + args, cwd=self.work,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def make_dxf(self, name="part.dxf"):
        from eesx.dxfw import Dxf
        path = os.path.join(self.work, name)
        Dxf().rect(0, 0, 100, 50).save(path)
        return path

    def test_check_gcode_and_machine_profile_and_overrides(self):
        path = self.write("project/jobs/cut.nc", "G21 G90 G94\nG0 Z5\nG0 X0 Y0\nG1 Z-1 F50\nG1 X10 F100\nM30\n")
        cad = os.path.join(self.work, "project", "cad")
        os.makedirs(cad)
        with open(os.path.join(cad, "machines.json"), "w", encoding="utf-8") as stream:
            json.dump({"machines": {"router": {"bed": [1300, 2500], "safe_z": 5,
                                                   "max_depth": 18, "max_feed": 6000,
                                                   "max_plunge": 1500, "z_max": 100, "units": "mm"}}}, stream)
        code, out, err = self.run_cli(["check", "gcode", path, "--machine", "router", "--bed", "10x10"])
        self.assertIn(code, (0, 1))
        self.assertIn("gcode.", out)
        code, out, err = self.run_cli(["check", "gcode", path, "--machine", "nope"])
        self.assertEqual(code, 2)
        self.assertIn("router", err)

    def test_check_dxf_clean_bed_forms_and_auto(self):
        path = self.make_dxf()
        code, out, err = self.run_cli(["check", "dxf", path])
        self.assertEqual(code, 0)
        self.assertIn("clean_mode: False", out)
        for bed in ("1300x2500", "1300,2500"):
            code, out, err = self.run_cli(["check", "dxf", path, "--clean", "--bed", bed])
            self.assertEqual(code, 0)
            self.assertIn("clean_mode: True", out)
        profile_dir = os.path.join(self.work, "project")
        os.makedirs(os.path.join(profile_dir, "cad"))
        with open(os.path.join(profile_dir, "cad", "machines.json"), "w", encoding="utf-8") as stream:
            json.dump({"machines": {"router": {"bed": [1300, 2500], "units": "mm"}}}, stream)
        nested = os.path.join(profile_dir, "sub", "part.dxf")
        os.makedirs(os.path.dirname(nested))
        from eesx.dxfw import Dxf
        Dxf().rect(0, 0, 100, 50).save(nested)
        code, out, err = self.run_cli(["check", "dxf", nested, "--machine", "router"])
        self.assertEqual(code, 0)
        code, out, err = self.run_cli(["check", "auto", path, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["kind"], "dxf")

    def test_check_all_kinds_dispatch(self):
        fixtures = {
            "gcode": ("x.nc", "G21\nG0 X0 Y0\nG1 X1 F100\nM30\n"),
            "stl": ("x.stl", "solid x\nf autocad\n"),
            "web": ("x.html", "<!doctype html><html><head><title>X</title></head>"
                              "<body><main><h1>X</h1></main></body></html>"),
            "diagram": ("x.svg", '<svg xmlns="http://www.w3.org/2000/svg"><rect id="a" x="0" y="0" width="10" height="10"/></svg>'),
            "doc": ("x.md", "# Heading\n\nShort text.\n"),
            "prose": ("x.txt", "This is a short practical note for the team."),
            "cite": ("x.md", "# Report\n\nA result [E1].\n\n## Sources\n\n"
                              "| ID | Source | Date |\n|---|---|---|\n| E1 | https://example.com | 2024-01-01 |\n"),
            "secrets": ("x.py", "password = 'example'\n"),
        }
        for kind, (name, text) in fixtures.items():
            path = self.write(kind + "/" + name, text)
            code, out, err = self.run_cli(["check", kind, path])
            self.assertIn(code, (0, 1), kind)
            self.assertTrue(out.startswith("EES check " + kind), kind)

    def test_check_json_out_strict_list_and_crash(self):
        path = self.write("x.html", "<html><body></body></html>")
        code, out, err = self.run_cli(["check", "--list"])
        self.assertEqual(code, 0)
        self.assertIn("--clean", out)
        code, out, err = self.run_cli(["check", "web", path, "--json", "--strict"])
        self.assertIn(code, (0, 1))
        self.assertEqual(sorted(json.loads(out)), ["counts", "facts", "kind", "rows", "target", "verdict"])
        report = os.path.join(self.work, "nested", "report.json")
        code, out, err = self.run_cli(["check", "web", path, "--out", report])
        self.assertTrue(os.path.isfile(report))
        with open(report, encoding="utf-8") as stream:
            self.assertEqual(json.load(stream)["kind"], "web")
        old = cli.importlib.import_module
        cli.importlib.import_module = lambda name: (_ for _ in ()).throw(RuntimeError("boom"))
        try:
            code, out, err = self.run_cli(["check", "web", path, "--json"])
        finally:
            cli.importlib.import_module = old
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["rows"][0]["id"], "web.crash")

    def test_pack_binview_and_cad_commands(self):
        path = self.write("note.txt", "hello\nworld\n")
        code, out, err = self.run_cli(["pack", path])
        self.assertEqual(code, 0)
        self.assertTrue(out)
        missing = self.run_bin(["binview", os.path.join(self.work, "missing")])
        self.assertEqual(missing.returncode, 1)
        shown = self.run_bin(["binview", "/bin/ls"])
        self.assertEqual(shown.returncode, 0)
        self.assertIn("Kind: elf", shown.stdout)
        checked = self.run_bin(["check", "prose", path, "--json"])
        self.assertIn(checked.returncode, (0, 1))
        self.assertTrue(checked.stdout.startswith("{"))
        initialized = self.run_bin(["cad", "init"])
        self.assertEqual(initialized.returncode, 0)
        self.assertTrue(os.path.isfile(os.path.join(self.work, "cad", "machines.json")))
        writer = os.path.join(self.work, "tools", "writer.py")
        code, out, err = self.run_cli(["cad", "writer", "--out", writer])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.isfile(writer))

    def test_cad_init_team_and_unknown_team(self):
        old = os.getcwd()
        os.chdir(self.work)
        try:
            code, out, err = self.run_cli(["cad", "init"])
            self.assertEqual(code, 0)
            with open(os.path.join(self.work, "cad", "machines.json"), encoding="utf-8") as stream:
                profile = json.load(stream)
            self.assertEqual(profile["machines"]["example-1325"]["bed"], [1300, 2500])
            code, out, err = self.run_cli(["cad", "init"])
            self.assertEqual(code, 2)
            code, out, err = self.run_cli(["cad", "init", "--force"])
            self.assertEqual(code, 0)
        finally:
            os.chdir(old)
        code, out, err = self.run_cli(["team"])
        self.assertEqual(code, 0)
        code, out, err = self.run_cli(["team", "cad" ])
        self.assertEqual(code, 0)
        code, out, err = self.run_cli(["team", "missing-team"])
        self.assertEqual(code, 2)

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, "lib", "eesx", "harness.py")), "harness not present yet")
    def test_harness_dispatch(self):
        code, out, err = self.run_cli(["harness", "list"])
        self.assertIn(code, (0, 1, 2))


if __name__ == "__main__":
    unittest.main()
