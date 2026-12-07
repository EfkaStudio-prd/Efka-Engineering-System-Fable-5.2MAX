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

cite = load("cite")


class CiteChecks(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.report = os.path.join(self.d, "REPORT.md")
        self.ledger = os.path.join(self.d, "EVIDENCE.md")
    def put(self, report, ledger=None):
        with open(self.report, "w", encoding="utf-8") as f: f.write(report)
        if ledger is not None:
            with open(self.ledger, "w", encoding="utf-8") as f: f.write(ledger)
        return cite.check_cite(self.report)
    def row(self, r, cid):
        return [x for x in r.rows if x["id"] == "cite." + cid][0]
    def good_ledger(self):
        return ("| ID | Claim | Source URL | Read date | Quote | Kind |\n"
                "|---|---|---|---|---|---|\n"
                "| E1 | Claim | https://example.org/a | 2026-12-01 | "
                "A quoted fact | primary |\n")
    def good_report(self):
        return "# Report\n\nThe result has 42 units [E1].\n\nThe result could not verify all regions.\n\n## Sources\nhttps://example.org/a\n"
    def test_clean(self):
        r = self.put(self.good_report(), self.good_ledger())
        self.assertEqual(r.verdict(), "PASS")
        self.assertEqual(self.row(r, "ledger")["status"], "PASS")
    def test_ledger_missing(self):
        r = self.put(self.good_report())
        self.assertEqual(self.row(r, "ledger")["status"], "FAIL")
    def test_ledger_no_rows(self):
        r = self.put(self.good_report(), "| ID | Source URL | Read date | Quote |\n|---|---|---|---|\n")
        self.assertEqual(self.row(r, "ledger")["status"], "FAIL")
    def test_bad_ledger_row(self):
        led = "| ID | Source URL | Read date | Quote |\n|---|---|---|---|\n| E1 | no | yesterday |  |\n"
        self.assertEqual(self.row(self.put(self.good_report(), led), "ledger_rows")["status"], "FAIL")
    def test_duplicate(self):
        led = self.good_ledger() + "| E1 | Other | https://example.org/b | 2026-12-01 | q | primary |\n"
        self.assertEqual(self.row(self.put(self.good_report(), led), "ledger_dupes")["status"], "FAIL")
    def test_cited_missing(self):
        r = self.put(self.good_report().replace("[E1]", "[E9]"), self.good_ledger())
        self.assertEqual(self.row(r, "cited_exist")["status"], "FAIL")
    def test_unused(self):
        led = self.good_ledger() + "| E2 | Other | https://example.org/b | 2026-12-01 | q | primary |\n"
        self.assertEqual(self.row(self.put(self.good_report(), led), "unused")["status"], "WARN")
    def test_uncited_number(self):
        r = self.put("# Report\n\nThere are 42 units here.\n\n## Sources\n", self.good_ledger())
        self.assertEqual(self.row(r, "uncited_numbers")["status"], "FAIL")
    def test_sources_missing(self):
        r = self.put("# Report\n\nClaim [E1].\n", self.good_ledger())
        self.assertEqual(self.row(r, "sources")["status"], "FAIL")
    def test_placeholder(self):
        r = self.put("# Report\n\nUse various sources [E1].\n\n## Sources\nhttps://example.org/a\n", self.good_ledger())
        self.assertEqual(self.row(r, "placeholders")["status"], "FAIL")
    def test_stale(self):
        led = self.good_ledger().replace("2026-12-01", "2026-01-01")
        r = self.put(self.good_report(), led)
        r = cite.check_cite(self.report, {"today": "2026-12-06"})
        self.assertEqual(self.row(r, "stale")["status"], "WARN")
    def test_secondary_info(self):
        led = self.good_ledger().replace("https://example.org/a", "https://youtube.com/watch")
        r = self.put(self.good_report().replace("https://example.org/a", "https://youtube.com/watch"), led)
        self.assertEqual(self.row(r, "secondary")["status"], "INFO")
    def test_require_quote_false(self):
        led = "| ID | Source URL | Read date |\n|---|---|---|\n| E1 | https://example.org/a | 2026-12-01 |\n"
        r = self.put(self.good_report(), led)
        r = cite.check_cite(self.report, {"require_quote": False})
        self.assertEqual(self.row(r, "ledger_rows")["status"], "PASS")



class SourceMode(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.report = os.path.join(self.d, "report.md")
        self.corpus = os.path.join(self.d, "corpus")
        os.makedirs(os.path.join(self.corpus, "old"))
        for name in ("D01-sheet-v1.md", "D02-sheet-v2.md", os.path.join("old", "D03-forum.txt")):
            with open(os.path.join(self.corpus, name), "w", encoding="utf-8") as f:
                f.write("x\n")
    def run_check(self, text, **opts):
        with open(self.report, "w", encoding="utf-8") as f:
            f.write(text)
        opts.setdefault("sources", self.corpus)
        return cite.check_cite(self.report, opts)
    def row(self, r, cid):
        return [x for x in r.rows if x["id"] == "cite." + cid][0]
    def test_ids_from_folder_and_file(self):
        self.assertEqual(cite.source_ids(self.corpus), {"D01-sheet-v1", "D02-sheet-v2", "D03-forum"})
        lst = os.path.join(self.d, "ids.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.write("# ids\n- `A1`\nB2 second document\n\n")
        self.assertEqual(cite.source_ids(lst), {"A1", "B2"})
        self.assertIsNone(cite.source_ids(os.path.join(self.d, "missing.txt")))
    def test_pass_without_ledger(self):
        r = self.run_check("The width is 1300 mm [D02-sheet-v2]. Weight was not found [D03-forum].\n")
        self.assertEqual(r.verdict(), "PASS")
        self.assertEqual(self.row(r, "ledger")["status"], "INFO")
        self.assertEqual(self.row(r, "sources")["status"], "INFO")
        self.assertEqual(r.facts["source_ids"], 3)
    def test_unknown_id_fails(self):
        r = self.run_check("The width is 1300 mm [D09-nope].\n")
        self.assertEqual(self.row(r, "cited_exist")["status"], "FAIL")
        self.assertIn("D09-nope", self.row(r, "cited_exist")["detail"])
    def test_no_citation_fails(self):
        r = self.run_check("The width is wide.\n")
        self.assertEqual(self.row(r, "cited_exist")["status"], "FAIL")
    def test_link_and_checkbox_are_not_citations(self):
        r = self.run_check("- [x] done\n\nSee [the sheet](https://example.org/a) for 1300 mm [D02-sheet-v2].\n")
        self.assertEqual(self.row(r, "cited_exist")["status"], "PASS")
    def test_empty_collection_fails(self):
        empty = os.path.join(self.d, "empty")
        os.makedirs(empty)
        r = self.run_check("Width 1300 mm [D02-sheet-v2].\n", sources=empty)
        self.assertEqual(self.row(r, "sources_read")["status"], "FAIL")
    def test_block_without_citation_fails(self):
        r = self.run_check("Width 1300 mm [D02-sheet-v2].\n\nSpeed is 24000 rpm.\n")
        self.assertEqual(self.row(r, "uncited_numbers")["status"], "FAIL")


class PerNumber(unittest.TestCase):
    def lone(self, text, sources=True):
        return cite.lone_numbers(text, sources)
    def test_shared_citation_is_flagged(self):
        self.assertEqual(self.lone("It lists 1500 mm, 6.0 kW and 24000 rpm [D05-spec]."), ["1500", "6.0"])
    def test_own_citation_each(self):
        self.assertEqual(self.lone("Width 1300 mm [D02-v2], power 3.5 kW [D02-v2], speed 24000 rpm [D02-v2]."), [])
    def test_joined_size_is_one_quantity(self):
        self.assertEqual(self.lone("Bed 1300 x 2500 mm [D02-v2] and 1500 mm by 3000 mm [D05-spec]."), [])
    def test_sentence_end_breaks_the_link(self):
        self.assertEqual(self.lone("The width is 1300 mm. See the sheet [D02-v2]."), ["1300"])
    def test_identifiers_dates_ranges_are_not_numbers(self):
        text = "Model S-1530 and R1325 v2, Q8, 3D view, range 10-20 mm, released 2024-02-15 [D11-rel] at 06:10 [D11-rel]."
        self.assertEqual(self.lone(text), [])
    def test_money_and_negative(self):
        self.assertEqual(self.lone("Price Rp1.250.000 [D10-p], depth -18.5 mm [D01-a], fee USD 80."), ["80"])
    def test_ledger_ids_only_in_ledger_mode(self):
        self.assertEqual(self.lone("It has 42 units [E1] and 7 spares [note].", sources=False), ["7"])
        self.assertEqual(self.lone("It has 42 units [E1] and 7 spares [note].", sources=True), [])
    def test_links_code_and_urls_ignored(self):
        self.assertEqual(self.lone("See [docs](https://x.org/a1) and `v 12` for 12 items [E2].", sources=False), [])
    def test_option_turns_info_into_failure(self):
        d = tempfile.mkdtemp()
        rp = os.path.join(d, "REPORT.md")
        with open(rp, "w", encoding="utf-8") as f:
            f.write("# R\n\n1. Sizes are 10 mm, 20 mm and 30 mm [E1].\n\nNot verified: none.\n\n## Sources\nhttps://example.org/a\n")
        with open(os.path.join(d, "EVIDENCE.md"), "w", encoding="utf-8") as f:
            f.write("| ID | Claim | Source URL | Read date | Quote | Kind |\n|---|---|---|---|---|---|\n"
                    "| E1 | c | https://example.org/a | 2026-12-01 | q | primary |\n")
        loose = cite.check_cite(rp)
        row = [x for x in loose.rows if x["id"] == "cite.per_number"][0]
        self.assertEqual(row["status"], "INFO")
        self.assertEqual(loose.facts["numbers_without_own_citation"], 2)
        strict = cite.check_cite(rp, {"per_number": True})
        row = [x for x in strict.rows if x["id"] == "cite.per_number"][0]
        self.assertEqual(row["status"], "FAIL")
        self.assertIn("line 3: 10", row["detail"])
    def test_option_passes_when_each_number_is_cited(self):
        d = tempfile.mkdtemp()
        rp = os.path.join(d, "report.md")
        os.makedirs(os.path.join(d, "c"))
        with open(os.path.join(d, "c", "A1.md"), "w", encoding="utf-8") as f:
            f.write("x\n")
        with open(rp, "w", encoding="utf-8") as f:
            f.write("Width 1300 mm [A1] and speed 24000 rpm [A1].\n")
        r = cite.check_cite(rp, {"sources": os.path.join(d, "c"), "per_number": True})
        self.assertEqual([x for x in r.rows if x["id"] == "cite.per_number"][0]["status"], "PASS")
        self.assertEqual(r.verdict(), "PASS")


if __name__ == "__main__":
    unittest.main()
