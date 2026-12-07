import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile

from docx import Document
from openpyxl import load_workbook

KEY_PATH = os.path.join(os.path.dirname(__file__), "key", "key.json")
ITEM_HEADERS = ["No", "Deskripsi", "Qty", "Satuan", "Harga Satuan", "Jumlah"]
SUMMARY_LABELS = ["Subtotal", "Diskon", "DPP", "PPN 11%", "Total", "DP 50%", "Sisa"]


def load_key():
    with open(KEY_PATH, encoding="utf-8") as stream:
        return json.load(stream)


def row(rows, name, ok, detail):
    rows.append({"id": "c1-quote." + name, "name": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:600]})


def run_lo(source, kind):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return None, "LibreOffice is not installed"
    temp = tempfile.mkdtemp(prefix="c1-lo-")
    inp = os.path.join(temp, "input")
    out = os.path.join(temp, "output")
    profile = os.path.join(temp, "profile")
    os.mkdir(inp); os.mkdir(out)
    copied = os.path.join(inp, os.path.basename(source))
    shutil.copy2(source, copied)
    target = "pdf" if kind == "pdf" else "xlsx"
    args = [exe, "--headless", "-env:UserInstallation=file://" + profile,
            "--convert-to", target, "--outdir", out, copied]
    try:
        proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        shutil.rmtree(temp, ignore_errors=True)
        return None, "LibreOffice conversion failed: %s" % exc
    result = os.path.join(out, os.path.splitext(os.path.basename(source))[0] + "." + target)
    if proc.returncode != 0 or not os.path.isfile(result):
        detail = (proc.stderr or proc.stdout).decode("utf-8", "replace")[:300]
        shutil.rmtree(temp, ignore_errors=True)
        return None, "LibreOffice conversion failed: " + detail
    # Copy the output to a second temporary location that survives cleanup.
    final = tempfile.mktemp(suffix="." + target, prefix="c1-result-")
    shutil.copy2(result, final)
    shutil.rmtree(temp, ignore_errors=True)
    return final, "LibreOffice conversion succeeded"


def cell_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def main(work):
    key = load_key()
    rows = []
    xlsx = os.path.join(work, "quote.xlsx")
    docx = os.path.join(work, "quote.docx")
    row(rows, "xlsx_exists", os.path.isfile(xlsx), "quote.xlsx exists")
    row(rows, "docx_exists", os.path.isfile(docx), "quote.docx exists")
    wb = None
    try:
        wb = load_workbook(xlsx, data_only=False)
        row(rows, "xlsx_opens", True, "Workbook opened")
    except Exception as exc:
        row(rows, "xlsx_opens", False, "Workbook did not open: %s" % exc)
    doc = None
    try:
        doc = Document(docx)
        row(rows, "docx_opens", True, "Document opened")
    except Exception as exc:
        row(rows, "docx_opens", False, "Document did not open: %s" % exc)
    pen = wb["Penawaran"] if wb and "Penawaran" in wb.sheetnames else None
    row(rows, "penawaran_sheet", pen is not None, "Sheets: %s" % (wb.sheetnames if wb else []))
    headers = [pen.cell(1, col).value for col in range(1, 7)] if pen else []
    row(rows, "item_headers", headers == ITEM_HEADERS, "Found headers: %s" % headers)
    item_rows = []
    if pen:
        for r in range(2, 9):
            item_rows.append([pen.cell(r, c).value for c in range(1, 7)])
    row(rows, "item_count", len(item_rows) == 7, "Found %d item rows" % len(item_rows))
    expected = [[i + 1] + item for i, item in enumerate(key["items"])]
    values_ok = len(item_rows) == 7 and all(
        item_rows[i][0] == expected[i][0] and item_rows[i][1:5] == expected[i][1:5]
        and all(cell_number(item_rows[i][j]) for j in (2, 4)) for i in range(min(7, len(item_rows))))
    row(rows, "item_values", values_ok, "Item descriptions, quantities, units, and prices match the order")
    formula_ok = len(item_rows) == 7 and all(isinstance(item_rows[i][5], str) and item_rows[i][5].startswith("=") for i in range(7))
    row(rows, "item_formulas", formula_ok, "Every item amount is a formula")
    summary = wb["Ringkasan"] if wb and "Ringkasan" in wb.sheetnames else None
    row(rows, "summary_sheet", summary is not None, "Summary sheet present")
    labels = [summary.cell(r, 1).value for r in range(1, 8)] if summary else []
    row(rows, "summary_labels", labels == SUMMARY_LABELS, "Found labels: %s" % labels)
    summary_formulas = summary is not None and all(
        isinstance(summary.cell(r, 2).value, str) and summary.cell(r, 2).value.startswith("=")
        for r in range(1, 8))
    row(rows, "summary_formulas", summary_formulas, "All summary values are formulas")
    errors = []
    if wb:
        for sheet in wb.worksheets:
            for line in sheet.iter_rows():
                for cell in line:
                    if isinstance(cell.value, str) and cell.value.upper() in ("#REF!", "#DIV/0!", "#NAME?", "#VALUE!", "#N/A", "#NUM!", "#NULL!"):
                        errors.append(sheet.title + "!" + cell.coordinate)
    row(rows, "xlsx_errors", wb is not None and not errors, "Error cells: %s" % errors)
    recalced, lo_detail = run_lo(xlsx, "xlsx") if os.path.isfile(xlsx) else (None, "quote.xlsx is missing")
    row(rows, "lo_recalc", recalced is not None, lo_detail)
    summary_values = {}
    if recalced:
        try:
            calculated = load_workbook(recalced, data_only=True)
            sheet = calculated["Ringkasan"]
            summary_values = {sheet.cell(r, 1).value: sheet.cell(r, 2).value for r in range(1, 8)}
        except Exception as exc:
            lo_detail += "; cached-value read failed: %s" % exc
    expected_values = {k: key[k.lower()] for k in []}
    expected_values = dict(zip(SUMMARY_LABELS, [key["subtotal"], key["diskon"], key["dpp"], key["ppn"], key["total"], key["dp"], key["sisa"]]))
    numeric_ok = bool(summary_values) and all(abs(float(summary_values.get(k, -1)) - v) < 0.01 for k, v in expected_values.items())
    row(rows, "summary_values", numeric_ok, "Calculated values: %s; expected: %s" % (summary_values, expected_values))
    text = ""
    tables = []
    title_ok = False
    page_words = 0
    if doc:
        text = "\n".join(p.text for p in doc.paragraphs) + "\n" + "\n".join(c.text for table in doc.tables for rowx in table.rows for c in rowx.cells)
        tables = doc.tables
        title_ok = any(p.text.strip() and p.style and p.style.name in ("Title", "Heading 1") for p in doc.paragraphs)
    row(rows, "docx_title", title_ok, "A non-empty Title or Heading 1 paragraph is required")
    facts = ["BR-CNC/012/2026", "6 Desember 2026", "CV Cipta Karya Nusantara", "Jalan Melati 18"]
    row(rows, "docx_facts", all(x in text for x in facts), "Quotation number, date, customer, and address are present")
    table_text = " ".join(c.text for table in tables for rowx in table.rows for c in rowx.cells)
    table_items_ok = len(tables) > 0 and all(item[0] in table_text for item in key["items"])
    row(rows, "docx_items", table_items_ok, "All seven item descriptions appear in a document table")
    row(rows, "docx_total_format", "Rp 17.926.500" in text and not re.search(r"Rp\s*17926500", text), "Grand total formatting is Rp 17.926.500")
    row(rows, "docx_terms", all(x in text for x in ("8.963.250", "12 hari kerja", "14 hari")), "Down payment, lead time, and validity are present")
    bad_words = [x for x in ("[Nama]", "XXX", "TBD", "lorem ipsum") if x.lower() in text.lower()]
    row(rows, "docx_placeholders", doc is not None and not bad_words, "Placeholder matches: %s" % bad_words)
    pdf, pdf_detail = run_lo(docx, "pdf") if os.path.isfile(docx) else (None, "quote.docx is missing")
    row(rows, "pdf_convert", pdf is not None, pdf_detail)
    pages = 0
    if pdf:
        try:
            pdfinfo = shutil.which("pdfinfo") or "pdfinfo"
            info = subprocess.run([pdfinfo, pdf], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=30, check=False)
            match = re.search(rb"^Pages:\s*(\d+)", info.stdout, re.M)
            pages = int(match.group(1)) if match else 0
        except (OSError, subprocess.TimeoutExpired):
            pages = 0
    row(rows, "docx_pages", 0 < pages <= 2, "PDF page count: %d" % pages)
    if pdf:
        try: os.unlink(pdf)
        except OSError: pass
    if recalced:
        try: os.unlink(recalced)
        except OSError: pass
    return rows


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        rows = main(args.work)
    except Exception as exc:
        rows = [{"id": "c1-quote.internal", "name": "internal", "status": "FAIL", "detail": str(exc)}]
    result = {"task": "c1-quote", "rows": rows, "passed": sum(x["status"] == "PASS" for x in rows), "total": len(rows)}
    with open(args.out, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    print("c1-quote: %d/%d checks passed" % (result["passed"], result["total"]))


if __name__ == "__main__":
    cli()
