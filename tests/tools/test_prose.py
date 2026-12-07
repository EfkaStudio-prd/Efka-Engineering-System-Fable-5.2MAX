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

prose = load("prose")


class ProseChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def run_text(self, text, opts=None):
        p = os.path.join(self.d, "sample.md")
        with open(p, "w", encoding="utf-8") as f: f.write(text)
        return prose.check_prose(p, opts)
    def row(self, rep, cid):
        return [x for x in rep.rows if x["id"] == "prose." + cid][0]
    def test_english_clean(self):
        r = self.run_text("# Report\nThis is a practical paragraph with direct wording and clear details.")
        self.assertEqual(self.row(r, "dashes")["status"], "PASS")
        self.assertEqual(self.row(r, "ai_vocab")["status"], "PASS")
    def test_indonesian_clean(self):
        r = self.run_text("# Laporan\nIni adalah paragraf sederhana dengan kata yang jelas dan contoh nyata untuk pembaca.", {"lang": "id"})
        self.assertEqual(r.facts["lang"], "id")
        self.assertEqual(self.row(r, "ai_vocab")["status"], "PASS")
    def test_dashes(self):
        r = self.run_text("A " + "\u2014" + " B")
        self.assertEqual(self.row(r, "dashes")["status"], "WARN")
    def test_not_but(self):
        self.assertEqual(self.row(self.run_text("It is not just useful but practical."), "not_but")["status"], "WARN")
    def test_vocab(self):
        self.assertEqual(self.row(self.run_text("We leverage a robust and seamless solution."), "ai_vocab")["status"], "WARN")
    def test_chatbot(self):
        self.assertEqual(self.row(self.run_text("I hope this helps."), "chatbot")["status"], "WARN")
    def test_disclaimer(self):
        self.assertEqual(self.row(self.run_text("As of my last update, facts may change."), "disclaimers")["status"], "WARN")
    def test_triad(self):
        text = "Clear, concise, and useful. Fast, simple, and direct. Small, plain, and useful."
        self.assertEqual(self.row(self.run_text(text), "triads")["status"], "WARN")
    def test_ing_tail(self):
        self.assertEqual(self.row(self.run_text("The result is clear, highlighting the main point."), "ing_tails")["status"], "WARN")
    def test_openers(self):
        self.assertEqual(self.row(self.run_text("Today we work. Today we test. Today we ship."), "openers")["status"], "WARN")
    def test_rhythm(self):
        text = " ".join(["Same words here now." for _ in range(9)])
        self.assertEqual(self.row(self.run_text(text), "rhythm")["status"], "WARN")
    def test_bold(self):
        self.assertEqual(self.row(self.run_text(" ".join(["**word**" for _ in range(10)])), "bold_scatter")["status"], "WARN")
    def test_emoji(self):
        self.assertEqual(self.row(self.run_text("\U0001F680 Launch"), "emoji_bullets")["status"], "WARN")
    def test_density_strict(self):
        r = self.run_text("I hope this helps. " * 3, {"strict": True, "max_density": 0.1})
        self.assertEqual(self.row(r, "chatbot")["status"], "FAIL")
        self.assertEqual(self.row(r, "density")["status"], "FAIL")
    def test_html_strip_and_curly_info(self):
        r = self.run_text("<p>Text with " + chr(0x201c) + "quotes" + chr(0x201d) + "</p>")
        self.assertEqual(self.row(r, "curly_quotes")["status"], "INFO")


if __name__ == "__main__":
    unittest.main()
