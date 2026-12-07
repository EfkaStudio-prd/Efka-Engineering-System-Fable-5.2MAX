import importlib.util
import json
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


pack = load("pack")


class PackTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()

    def put(self, name, text, binary=False):
        p = os.path.join(self.td, name)
        with open(p, "wb" if binary else "w") as f: f.write(text)
        return p

    def test_code_nested_defs_imports_markers(self):
        source = ("import os\nfrom sys import path\nCONST = 3\nclass Outer:\n"
                  "    class Inner:\n        def run(self):\n            pass\n# TODO later\n")
        p = self.put("x.py", source)
        r = pack.pack(p)
        self.assertTrue(r["ok"]); self.assertEqual(r["kind"], "code")
        self.assertIn("L4: class Outer", r["text"])
        self.assertIn("L5: class Inner", r["text"])
        self.assertIn("L6: def run", r["text"])
        self.assertIn("lines 8", r["text"])

    def test_markdown_headings_sections(self):
        p = self.put("x.md", "# One\na\nb\n## Two\nc\n")
        r = pack.pack(p)
        self.assertEqual(r["kind"], "markdown")
        self.assertIn("L1: # One (3 lines)", r["text"])
        self.assertIn("L4: ## Two (2 lines)", r["text"])

    def test_json_depth_and_types(self):
        p = self.put("x.json", json.dumps({"b": [1, 2], "a": "yes"}))
        r = pack.pack(p)
        self.assertEqual(r["kind"], "json")
        self.assertIn("a: str = yes", r["text"])
        self.assertIn("b: array[2]", r["text"])

    def test_csv_shape_and_numeric_range(self):
        p = self.put("x.csv", "name,n\na,2\nb,5\n")
        r = pack.pack(p)
        self.assertEqual(r["kind"], "csv")
        self.assertIn("n: int", r["text"])
        self.assertIn("min 2.0, max 5.0", r["text"])
        self.assertIn("first rows", r["text"])

    def test_log_patterns_signal_and_timestamps(self):
        rows = ["2026-12-06 10:00:00 INFO noise %d" % i for i in range(3000)]
        rows[100] = "2026-12-06 10:00:00 ERROR bad 123"
        rows[1000] = "2026-12-06 10:01:00 ERROR bad 456"
        rows[2000] = "2026-12-06 10:02:00 timeout 789"
        p = self.put("x.log", "\n".join(rows) + "\n")
        r = pack.pack(p)
        self.assertEqual(r["kind"], "log")
        self.assertIn("signal:", r["text"])
        self.assertIn("timestamps:", r["text"])
        self.assertEqual(r["lines"], 3000)

    def test_binary(self):
        p = self.put("x.bin", b"abc\x00\x01", binary=True)
        r = pack.pack(p)
        self.assertEqual(r["kind"], "binary")
        self.assertIn("ees binview", r["text"])

    def test_folder_tree_entries_and_extensions(self):
        os.mkdir(os.path.join(self.td, "sub"))
        self.put("README.md", "hi")
        self.put("a.py", "pass")
        self.put("sub", "ignored") if False else None
        with open(os.path.join(self.td, "sub", "b.txt"), "w") as f: f.write("x")
        os.mkdir(os.path.join(self.td, "node_modules"))
        self.put("node_modules", "ignored") if False else None
        r = pack.pack(self.td)
        self.assertEqual(r["kind"], "folder")
        self.assertIn("files: 3", r["text"])
        self.assertIn("README.md", r["text"])
        self.assertIn("sub/b.txt", r["text"])

    def test_grep_context_and_total(self):
        p = self.put("x.txt", "zero\nmatch one\nafter\nmatch two\nend\n")
        r = pack.pack(p, {"grep": "match", "context": 1})
        self.assertIn("grep matches: 2", r["text"])
        self.assertIn("L1: zero", r["text"])
        self.assertIn("L4: match two", r["text"])

    def test_budget_truncates_whole_lines(self):
        p = self.put("x.txt", "\n".join("line %d" % i for i in range(50)))
        r = pack.pack(p, {"budget": 180})
        self.assertTrue(r["truncated"])
        self.assertLessEqual(len(r["text"]), 180)
        self.assertIn("truncated:", r["text"])

    def test_unreadable_and_invalid_regex(self):
        r = pack.pack(os.path.join(self.td, "missing.txt"))
        self.assertFalse(r["ok"]); self.assertIn("unreadable", r["text"])
        p = self.put("x.txt", "x\n")
        r = pack.pack(p, {"grep": "["})
        self.assertFalse(r["ok"]); self.assertIn("invalid regular expression", r["text"])


if __name__ == "__main__":
    unittest.main()
