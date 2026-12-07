import importlib.util
import os
import sys
import tempfile
import unittest
import shutil
import zipfile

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


office = load("office")


def write_zip(path, parts):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)


def docx_parts(text=None, empty=False, skip=False):
    words = text or ("This document contains enough ordinary words to pass the minimum text "
                    "requirement for a clean document fixture with useful content.")
    heading = "Heading 1" if not skip else "Heading 3"
    body = "<w:p><w:pPr><w:pStyle w:val=\"%s\"/></w:pPr><w:r><w:t>Title</w:t></w:r></w:p>" % heading
    if empty:
        body += "<w:p/><w:p/><w:p/>"
    body += "<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % words
    return {"word/document.xml": ("<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
            "<w:body>%s</w:body></w:document>" % body),
            "word/styles.xml": "<w:styles xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"/>",
            "docProps/core.xml": ("<cp:coreProperties xmlns:cp=\"http://schemas.openxmlformats.org/package/2006/metadata/core-properties\" "
            "xmlns:dc=\"http://purl.org/dc/elements/1.1/\"><dc:title>Test</dc:title>"
            "</cp:coreProperties>")}


def ppt_parts(slide):
    pres = ("<p:presentation xmlns:p=\"http://schemas.openxmlformats.org/presentationml/2006/main\" "
            "xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\">"
            "<p:sldIdLst><p:sldId id=\"1\" r:id=\"rId1\"/></p:sldIdLst></p:presentation>")
    rel = ("<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
           "<Relationship Id=\"rId1\" Target=\"slides/slide1.xml\" Type=\"x\"/></Relationships>")
    return {"ppt/presentation.xml": pres,
            "ppt/_rels/presentation.xml.rels": rel, "ppt/slides/slide1.xml": slide}


def xlsx_parts(cell):
    wb = ("<workbook xmlns=\"http://schemas.openxmlformats.org/spreadsheetml/2006/main\" "
          "xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\">"
          "<sheets><sheet name=\"Sheet1\" sheetId=\"1\" r:id=\"rId1\"/></sheets></workbook>")
    rel = ("<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
           "<Relationship Id=\"rId1\" Target=\"worksheets/sheet1.xml\" Type=\"x\"/></Relationships>")
    return {"xl/workbook.xml": wb, "xl/_rels/workbook.xml.rels": rel,
            "xl/worksheets/sheet1.xml": ("<worksheet xmlns=\"http://schemas.openxmlformats.org/spreadsheetml/2006/main\">"
            "<sheetData><row r=\"1\">%s</row></sheetData></worksheet>" % cell)}


class OfficeAlwaysOn(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
    def path(self, name, parts):
        p = os.path.join(self.d, name)
        write_zip(p, parts)
        return p
    def row(self, rep, cid):
        return [x for x in rep.rows if x["id"] == "doc." + cid][-1]
    def test_docx_clean(self):
        r = office.check_doc(self.path("a.docx", docx_parts()))
        self.assertEqual(self.row(r, "parse")["status"], "PASS")
        self.assertEqual(self.row(r, "docx_text")["status"], "PASS")
    def test_docx_short(self):
        r = office.check_doc(self.path("a.docx", docx_parts("short")))
        self.assertEqual(self.row(r, "docx_text")["status"], "FAIL")
    def test_docx_heading(self):
        r = office.check_doc(self.path("a.docx", docx_parts("word " * 22, skip=True)))
        self.assertEqual(self.row(r, "docx_heading_order")["status"], "PASS")
    def test_docx_empty_paras(self):
        r = office.check_doc(self.path("a.docx", docx_parts(empty=True)))
        self.assertEqual(self.row(r, "docx_empty_paras")["status"], "WARN")
    def test_docx_bad_zip(self):
        p = os.path.join(self.d, "a.docx")
        with open(p, "wb") as f: f.write(b"not zip")
        self.assertEqual(self.row(office.check_doc(p), "parse")["status"], "FAIL")
    def test_pptx_no_title(self):
        slide = ("<p:sld xmlns:p=\"http://schemas.openxmlformats.org/presentationml/2006/main\"><p:cSld>"
                 "<p:spTree><p:sp><p:nvSpPr><p:cNvPr id=\"1\" name=\"x\"/>"
                 "<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:txBody xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\">"
                 "<a:p><a:r><a:rPr sz=\"800\"/><a:t>Tiny</a:t></a:r></a:p></p:txBody>"
                 "</p:sp></p:spTree></p:cSld></p:sld>")
        r = office.check_doc(self.path("a.pptx", ppt_parts(slide)))
        self.assertEqual(self.row(r, "pptx_titles")["status"], "FAIL")
        self.assertEqual(self.row(r, "pptx_font_size")["status"], "FAIL")
    def test_pptx_empty(self):
        xml = "<p:presentation xmlns:p=\"http://schemas.openxmlformats.org/presentationml/2006/main\"/>"
        p = self.path("a.pptx", {"ppt/presentation.xml": xml})
        self.assertEqual(self.row(office.check_doc(p), "pptx_slides")["status"], "FAIL")
    def test_pptx_words(self):
        slide = ("<p:sld xmlns:p=\"http://schemas.openxmlformats.org/presentationml/2006/main\"><p:cSld>"
                 "<p:spTree><p:sp><p:nvSpPr><p:cNvPr/><p:cNvSpPr/><p:nvPr>"
                 "<p:ph type=\"title\"/></p:nvPr></p:nvSpPr><p:txBody xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\">"
                 "<a:p><a:r><a:t>Title %s</a:t></a:r></a:p></p:txBody></p:sp>"
                 "</p:spTree></p:cSld></p:sld>" % ("word " * 100))
        r = office.check_doc(self.path("a.pptx", ppt_parts(slide)), {"max_words_per_slide": 90})
        self.assertEqual(self.row(r, "pptx_words")["status"], "WARN")
    def test_xlsx_clean(self):
        c = '<c r="A1" t="n"><v>1</v></c><c r="A2"><f>SUM(A1)</f><v>1</v></c>'
        r = office.check_doc(self.path("a.xlsx", xlsx_parts(c)))
        self.assertEqual(self.row(r, "xlsx_errors")["status"], "PASS")
        self.assertEqual(self.row(r, "xlsx_formulas")["status"], "PASS")
    def test_xlsx_error(self):
        c = '<c r="A1" t="e"><v>#REF!</v></c>'
        self.assertEqual(self.row(office.check_doc(self.path("a.xlsx", xlsx_parts(c)),), "xlsx_errors")["status"], "FAIL")
    def test_xlsx_cached(self):
        c = '<c r="A1"><f>1+1</f></c>'
        self.assertEqual(self.row(office.check_doc(self.path("a.xlsx", xlsx_parts(c))), "xlsx_cached")["status"], "WARN")
    def test_xlsx_typed_total(self):
        c = '<c r="A1" t="inlineStr"><is><t>Total</t></is></c><c r="B1"><v>10</v></c>'
        self.assertEqual(self.row(office.check_doc(self.path("a.xlsx", xlsx_parts(c))), "xlsx_hardcoded_totals")["status"], "WARN")
    def test_xlsx_text_number(self):
        c = '<c r="A1"><v>10</v></c><c r="A2" t="inlineStr"><is><t>1250000</t></is></c>'
        self.assertEqual(self.row(office.check_doc(self.path("a.xlsx", xlsx_parts(c))), "xlsx_text_numbers")["status"], "WARN")
    def test_xlsx_empty(self):
        self.assertEqual(self.row(office.check_doc(self.path("a.xlsx", xlsx_parts(""))), "xlsx_sheets")["status"], "FAIL")
    def test_markdown_clean(self):
        p = os.path.join(self.d, "a.md"); open(p, "w").write("# Title\n## Part\nA paragraph.")
        r = office.check_doc(p); self.assertEqual(self.row(r, "md_h1")["status"], "PASS")
    def test_markdown_heading_skip(self):
        p = os.path.join(self.d, "a.md"); open(p, "w").write("# Title\n### Skip")
        self.assertEqual(self.row(office.check_doc(p), "md_heading_order")["status"], "FAIL")
    def test_markdown_link(self):
        p = os.path.join(self.d, "a.md"); open(p, "w").write("# T\n[x](missing.md)")
        self.assertEqual(self.row(office.check_doc(p), "md_links")["status"], "FAIL")
    def test_markdown_h1(self):
        p = os.path.join(self.d, "a.md"); open(p, "w").write("## No h1")
        self.assertEqual(self.row(office.check_doc(p), "md_h1")["status"], "WARN")
    def test_pdf_missing(self):
        p = os.path.join(self.d, "a.pdf"); open(p, "wb").write(b"bad")
        self.assertTrue(office.check_doc(p).rows)
    def test_unknown(self):
        r = office.check_doc(os.path.join(self.d, "a.bin")); self.assertEqual(self.row(r, "parse")["status"], "FAIL")
    def test_placeholder(self):
        r = office.check_doc(self.path("a.docx", docx_parts("lorem ipsum " + "word " * 22)))
        self.assertEqual(self.row(r, "placeholder")["status"], "FAIL")
    def test_docx_tables(self):
        parts = docx_parts("word " * 22)
        table = "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Head</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
        parts["word/document.xml"] = parts["word/document.xml"].replace("</w:body>", table + "</w:body>")
        self.assertEqual(self.row(office.check_doc(self.path("a.docx", parts)), "docx_tables")["status"], "WARN")
    def test_pptx_overflow_row_exists(self):
        r = office.check_doc(self.path("a.pptx", ppt_parts("<p:sld xmlns:p=\"http://schemas.openxmlformats.org/presentationml/2006/main\"/>")))
        self.assertTrue(self.row(r, "pptx_overflow"))
    def test_xlsx_recalc_not_requested(self):
        r = office.check_doc(self.path("a.xlsx", xlsx_parts('<c r="A1"><v>1</v></c>')))
        self.assertEqual(self.row(r, "xlsx_recalc")["status"], "INFO")


class OptionalOffice(unittest.TestCase):
    available = all(importlib.util.find_spec(x) is not None for x in ("docx", "openpyxl", "pptx"))

    @unittest.skipUnless(available, "Office libraries unavailable")
    def test_real_docx_clean(self):
        from docx import Document
        p = os.path.join(tempfile.mkdtemp(), "real.docx")
        d = Document()
        d.core_properties.title = "Real test"
        d.add_heading("Title", level=1)
        paragraph = ("This document has enough ordinary words to satisfy the minimum document text "
                     "rule and represent a clean fixture for deterministic checking.")
        d.add_paragraph(paragraph)
        d.save(p)
        r = office.check_doc(p)
        self.assertEqual(self.row(r, "docx_text")["status"], "PASS")
        self.assertEqual(self.row(r, "docx_headings")["status"], "PASS")

    @unittest.skipUnless(available, "Office libraries unavailable")
    def test_real_workbooks(self):
        import openpyxl
        d = tempfile.mkdtemp()
        p = os.path.join(d, "formula.xlsx")
        wb = openpyxl.Workbook(); ws = wb.active; ws["A1"] = 2; ws["A2"] = "=SUM(A1)"; wb.save(p)
        r = office.check_doc(p)
        self.assertEqual(self.row(r, "xlsx_formulas")["status"], "PASS")
        p2 = os.path.join(d, "bad.xlsx")
        wb = openpyxl.Workbook(); ws = wb.active; ws["A1"] = "Total"; ws["B1"] = 4; ws["C1"] = "#REF!"; wb.save(p2)
        r = office.check_doc(p2)
        self.assertEqual(self.row(r, "xlsx_errors")["status"], "FAIL")
        self.assertEqual(self.row(r, "xlsx_hardcoded_totals")["status"], "WARN")

    @unittest.skipUnless(available, "Office libraries unavailable")
    def test_real_pptx_missing_title_and_tiny_text(self):
        from pptx import Presentation
        from pptx.util import Pt
        p = os.path.join(tempfile.mkdtemp(), "real.pptx")
        prs = Presentation(); slide = prs.slides.add_slide(prs.slide_layouts[6])
        box = slide.shapes.add_textbox(0, 0, 1000000, 500000); box.text_frame.text = "Tiny text"
        box.text_frame.paragraphs[0].runs[0].font.size = Pt(8)
        prs.save(p)
        r = office.check_doc(p)
        self.assertEqual(self.row(r, "pptx_titles")["status"], "FAIL")
        self.assertEqual(self.row(r, "pptx_font_size")["status"], "FAIL")

    @unittest.skipUnless(shutil.which("soffice") or shutil.which("libreoffice"), "LibreOffice unavailable")
    def test_recalc_path(self):
        import openpyxl
        p = os.path.join(tempfile.mkdtemp(), "recalc.xlsx")
        wb = openpyxl.Workbook(); ws = wb.active; ws["A1"] = 2; ws["A2"] = "=SUM(A1)"; wb.save(p)
        r = office.check_doc(p, {"recalc": True})
        self.assertTrue(any(x["id"] == "doc.xlsx_recalc" for x in r.rows))

    def row(self, rep, cid):
        return [x for x in rep.rows if x["id"] == "doc." + cid][-1]


if __name__ == "__main__":
    unittest.main()
