"""Deterministic quality checks for Office OOXML, Markdown, and PDF files."""
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from eesx.core import Report, num
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"w": W, "a": A, "p": P, "r": R}
PLACEHOLDERS = ("lorem ipsum", "TODO", "TBD", "XXX", "[placeholder]", "insert text here", "Click to add", "your text here")
ERRORS = ("#REF!", "#DIV/0!", "#NAME?", "#VALUE!", "#N/A", "#NUM!", "#NULL!")
def _local(tag):
    return tag.rsplit("}", 1)[-1]
def _xml(data):
    try:
        return ET.fromstring(data)
    except (ET.ParseError, ValueError, TypeError):
        return None
def _texts(root):
    if root is None:
        return []
    return [x.text or "" for x in root.iter() if _local(x.tag) in ("t", "text")]
def _words(text):
    return len(re.findall(r"\b[\w][\w'/-]*\b", text or "", re.UNICODE))
def _placeholder(text):
    low = (text or "").lower()
    return [x for x in PLACEHOLDERS if x.lower() in low]
def _zip(path):
    try:
        z = zipfile.ZipFile(path, "r")
        bad = z.testzip()
        if bad:
            z.close()
            return None
        return z
    except (OSError, zipfile.BadZipFile, ValueError):
        return None
def _entry(z, name):
    try:
        return z.read(name)
    except (KeyError, OSError, RuntimeError):
        return None
def _rels(z, name):
    base = name.rsplit("/", 1)[0] if "/" in name else ""
    relname = (base + "/_rels/" + name.rsplit("/", 1)[-1] + ".rels") if base else ("_rels/" + name + ".rels")
    root = _xml(_entry(z, relname))
    out = {}
    if root is not None:
        for rel in root:
            rid = rel.attrib.get("Id")
            target = rel.attrib.get("Target", "")
            if target.startswith("/"):
                target = target[1:]
            else:
                target = os.path.normpath(os.path.join(base, target)).replace("\\", "/")
            out[rid] = target
    return out
def _parse_fail(rep, msg):
    rep.fail("parse", msg)
def _common(rep, text):
    hits = _placeholder(text)
    rep.ok("placeholder", "No placeholder text was found", not hits, "; ".join(hits))
def _docx(rep, path, opts):
    z = _zip(path)
    if z is None:
        _parse_fail(rep, "File is missing or is not a readable ZIP archive")
        _docx_empty(rep)
        return
    root = _xml(_entry(z, "word/document.xml"))
    styles = _xml(_entry(z, "word/styles.xml"))
    core = _xml(_entry(z, "docProps/core.xml"))
    if root is None:
        _parse_fail(rep, "word/document.xml is missing or malformed XML")
        _docx_empty(rep)
        z.close()
        return
    rep.ok("parse", "DOCX XML parts are well formed", True)
    text = "\n".join(_texts(root))
    rep.fact("words", _words(text))
    _common(rep, text)
    rep.ok("docx_text", "Document contains at least 20 words", _words(text) >= 20, "Found %d words" % _words(text))
    style_names = {}
    if styles is not None:
        for st in styles.iter("{%s}style" % W):
            sid = st.attrib.get("{%s}styleId" % W, "")
            nm = st.find("{%s}name" % W)
            style_names[sid] = nm.attrib.get("{%s}val" % W, "") if nm is not None else ""
    levels = []
    for p in root.iter("{%s}p" % W):
        ps = p.find("{%s}pPr/{%s}pStyle" % (W, W))
        sid = ps.attrib.get("{%s}val" % W, "") if ps is not None else ""
        ol = p.find("{%s}pPr/{%s}outlineLvl" % (W, W))
        lvl = None
        if ol is not None:
            try:
                lvl = int(ol.attrib.get("{%s}val" % W, "0"))
            except ValueError:
                lvl = 0
        elif sid.lower().startswith(("heading", "title")) or style_names.get(sid, "").lower().startswith(("heading", "judul")):
            m = re.search(r"(\d+)", sid + style_names.get(sid, ""))
            lvl = int(m.group(1)) if m else 1
        if lvl is not None:
            levels.append(lvl)
    rep.fact("headings", len(levels))
    rep.ok("docx_headings", "Document has heading paragraphs", bool(levels), "No heading style or outline level found")
    skipped = any(b > a + 1 for a, b in zip(levels, levels[1:]))
    rep.ok("docx_heading_order", "Heading levels do not skip downward", not skipped, "Heading levels: %s" % levels)
    title = ""
    if core is not None:
        for x in core.iter():
            if _local(x.tag) == "title":
                title = x.text or ""
                break
    rep.soft("docx_title_prop", "Core properties contain a document title", bool(title), "dc:title is missing or empty")
    paras = root.findall(".//{%s}p" % W)
    empty_runs = 0
    max_empty = 0
    for p in paras:
        if not "".join(_texts(p)).strip():
            empty_runs += 1
            max_empty = max(max_empty, empty_runs)
        else:
            empty_runs = 0
    rep.soft("docx_empty_paras", "No run of three or more empty paragraphs", max_empty < 3, "Longest empty run: %d" % max_empty)
    tables = root.findall(".//{%s}tbl" % W)
    rep.fact("tables", len(tables))
    table_warn = []
    for i, tbl in enumerate(tables, 1):
        row = tbl.find("{%s}tr" % W)
        if row is None:
            continue
        header = row.find(".//{%s}tblHeader" % W) is not None
        bold = bool(row.findall(".//{%s}b" % W))
        if not header and not bold:
            table_warn.append(str(i))
    if tables:
        rep.soft("docx_tables", "Tables have a marked or bold header row", not table_warn, "Tables without a header row: " + ", ".join(table_warn))
    else:
        rep.info("docx_tables", "No tables found")
    pics = root.findall(".//{%s}docPr" % W) + root.findall(".//{%s}docPr" % "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing")
    missing_alt = [x.attrib.get("id", "?") for x in pics if not x.attrib.get("descr", "").strip()]
    rep.fact("images", len(pics))
    rep.soft("docx_images_alt", "Pictures have alternative descriptions", not missing_alt, "Pictures without descr: " + ", ".join(missing_alt))
    z.close()
def _docx_empty(rep):
    rep.fact("words", 0)
    rep.fact("headings", 0)
    rep.fact("tables", 0)
    rep.fact("images", 0)
    _common(rep, "")
    rep.ok("docx_text", "Document contains at least 20 words", False, "Found 0 words")
    rep.ok("docx_headings", "Document has heading paragraphs", False, "No heading style or outline level found")
    rep.ok("docx_heading_order", "Heading levels do not skip downward", True)
    rep.soft("docx_title_prop", "Core properties contain a document title", False, "dc:title is missing or empty")
    rep.soft("docx_empty_paras", "No run of three or more empty paragraphs", True)
    rep.info("docx_tables", "No tables found")
    rep.soft("docx_images_alt", "Pictures have alternative descriptions", True)
def _slide_text(shape):
    return "".join(_texts(shape))
def _pptx(rep, path, opts):
    z = _zip(path)
    if z is None:
        _parse_fail(rep, "File is missing or is not a readable ZIP archive")
        _ppt_empty(rep)
        return
    pres = _xml(_entry(z, "ppt/presentation.xml"))
    if pres is None:
        _parse_fail(rep, "ppt/presentation.xml is missing or malformed XML")
        _ppt_empty(rep)
        z.close()
        return
    rels = _rels(z, "ppt/presentation.xml")
    slides = []
    sldlst = pres.find("{%s}sldIdLst" % P)
    if sldlst is not None:
        for sld in sldlst:
            target = rels.get(sld.attrib.get("{%s}id" % R))
            if target and not target.startswith("ppt/"):
                target = "ppt/" + target
            if target:
                slides.append(target)
    rep.ok("parse", "PPTX XML parts are well formed", True)
    rep.fact("slides", len(slides))
    rep.ok("pptx_slides", "Presentation contains slides", bool(slides), "Found %d slides" % len(slides))
    all_fonts, no_title, empty_ph, long_slides, tiny, overflow, missing_alt = set(), [], [], [], [], [], []
    image_count = 0
    notes = 0
    maxwords = int(opts.get("max_words_per_slide", 90))
    minfont = float(opts.get("min_font_pt", 12.0))
    total_words = 0
    for sn, target in enumerate(slides, 1):
        root = _xml(_entry(z, target))
        if root is None:
            no_title.append(str(sn))
            continue
        shapes = root.findall(".//{%s}sp" % P)
        title = False
        slide_words = 0
        slide_text = ""
        for shp in shapes:
            txt = _slide_text(shp)
            slide_text += txt + " "
            slide_words += _words(txt)
            ph = shp.find("{%s}nvSpPr/{%s}nvPr/{%s}ph" % (P, P, P))
            if ph is not None and ph.attrib.get("type", "") in ("title", "ctrTitle"):
                title = True
                if txt.strip() == "":
                    empty_ph.append(str(sn))
            if ph is not None and txt.strip() == "" and shp.find(".//{%s}blip" % A) is None:
                empty_ph.append(str(sn))
            for rpr in shp.findall(".//{%s}rPr" % A) + shp.findall(".//{%s}defRPr" % A):
                if "sz" in rpr.attrib:
                    try:
                        size = float(rpr.attrib["sz"]) / 100.0
                        if size < 10:
                            tiny.append("%d:%.1f" % (sn, size))
                        elif size < minfont:
                            tiny.append("%d:%.1f" % (sn, size))
                    except ValueError:
                        pass
                rf = rpr.find("{%s}latin" % A)
                if rf is not None and rf.attrib.get("typeface"):
                    all_fonts.add(rf.attrib["typeface"])
            ext = shp.find(".//{%s}xfrm/{%s}ext" % (P, A))
            if ext is not None:
                try:
                    cx, cy = float(ext.attrib.get("cx", 0)) / 12700.0, float(ext.attrib.get("cy", 0)) / 12700.0
                    rpr = shp.find(".//{%s}rPr[@sz]" % A)
                    if rpr is not None:
                        size = float(rpr.attrib["sz"]) / 100.0
                        cap = (cx / (0.5 * size)) * (cy / (1.2 * size))
                        if len(txt) > 1.15 * cap:
                            overflow.append("%d:%d>%.0f" % (sn, len(txt), 1.15 * cap))
                except (ValueError, TypeError, ZeroDivisionError):
                    pass
        for pic in root.findall(".//{%s}pic" % P):
            image_count += 1
            nv = pic.find("{%s}nvPicPr/{%s}cNvPr" % (P, P))
            if nv is None or not nv.attrib.get("descr", "").strip():
                missing_alt.append(str(sn))
        if not title:
            no_title.append(str(sn))
        if slide_words > maxwords:
            long_slides.append("%d:%d" % (sn, slide_words))
        total_words += slide_words
        if any(_texts(_xml(_entry(z, "ppt/notesSlides/notesSlide%d.xml" % sn))) for _ in [0]):
            notes += 1
    rep.fact("words", total_words)
    rep.fact("words_per_slide", (float(total_words) / len(slides)) if slides else 0)
    rep.ok("pptx_titles", "Every slide has a title placeholder", not no_title, "Slides without title: " + ", ".join(no_title))
    rep.soft("pptx_empty_placeholders", "No empty placeholder shapes", not empty_ph,
             "Empty placeholders on slides: " + ", ".join(sorted(set(empty_ph))))
    rep.soft("pptx_words", "Slides stay within the word limit", not long_slides, "Slides over %d words: %s" % (maxwords, ", ".join(long_slides)))
    # Tiny explicit runs are a FAIL under 10pt and WARN under the configured minimum.
    hardtiny = [x for x in tiny if float(x.split(":", 1)[1]) < 10]
    rep.ok("pptx_font_size", "Explicit font sizes meet the minimum of 10 pt", not hardtiny, "Runs below 10 pt: " + ", ".join(hardtiny))
    if not hardtiny and tiny:
        rep.soft("pptx_font_size", "Explicit font sizes meet the configured minimum", False, "Runs below %.1f pt: %s" % (minfont, ", ".join(tiny)))
    elif not tiny:
        rep.info("pptx_font_size", "No explicit run sizes found")
    rep.soft("pptx_overflow", "Text fits its explicitly sized shape", not overflow, "Possible overflow: " + ", ".join(overflow))
    rep.soft("pptx_fonts", "No more than three explicit latin typefaces are used", len(all_fonts) <= 3, "Typefaces: " + ", ".join(sorted(all_fonts)))
    rep.info("pptx_notes", "Speaker notes found on %d slides" % notes)
    rep.soft("pptx_images_alt", "Pictures have alternative descriptions", not missing_alt,
             "Pictures without descr on slides: " + ", ".join(missing_alt))
    rep.fact("images", image_count)
    slide_parts = []
    for sname in slides:
        sr = _xml(_entry(z, sname))
        slide_parts.append(_slide_text(sr) if sr is not None else "")
    _common(rep, " ".join(slide_parts))
    z.close()
def _ppt_empty(rep):
    for k, v in (("slides", 0), ("words", 0), ("words_per_slide", 0), ("images", 0)):
        rep.fact(k, v)
    rep.ok("pptx_slides", "Presentation contains slides", False, "Found 0 slides")
    rep.ok("pptx_titles", "Every slide has a title placeholder", False, "No slides")
    empty_checks = (("pptx_empty_placeholders", "No empty placeholder shapes"),
                    ("pptx_words", "Slides stay within the word limit"),
                    ("pptx_overflow", "Text fits its explicitly sized shape"),
                    ("pptx_fonts", "No more than three explicit latin typefaces are used"),
                    ("pptx_images_alt", "Pictures have alternative descriptions"))
    for cid, msg in empty_checks:
        rep.info(cid, msg + "; no slides to inspect")
    rep.info("pptx_font_size", "No explicit run sizes found")
    rep.info("pptx_notes", "Speaker notes found on 0 slides")
    _common(rep, "")
def _xlsx(rep, path, opts):
    z = _zip(path)
    if z is None:
        _parse_fail(rep, "File is missing or is not a readable ZIP archive")
        _xlsx_empty(rep)
        return
    wb = _xml(_entry(z, "xl/workbook.xml"))
    if wb is None:
        _parse_fail(rep, "xl/workbook.xml is missing or malformed XML")
        _xlsx_empty(rep)
        z.close()
        return
    rels = _rels(z, "xl/workbook.xml")
    shared = []
    ss = _xml(_entry(z, "xl/sharedStrings.xml"))
    if ss is not None:
        for si in ss.findall("{%s}si" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main"):
            shared.append("".join(_texts(si)))
    sheets = []
    for sh in wb.findall(".//{%s}sheet" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main"):
        target = rels.get(sh.attrib.get("{%s}id" % R), "")
        if target and not target.startswith("xl/"):
            target = "xl/" + target
        sheets.append((sh.attrib.get("name", ""), target))
    rep.ok("parse", "XLSX XML parts are well formed", True)
    data = []
    alltext = []
    formula_count = 0
    cached_missing = []
    errors = []
    typed_totals = []
    numeric_cols = {}
    text_numbers = []
    for sname, target in sheets:
        root = _xml(_entry(z, target))
        if root is None:
            continue
        for row in root.findall(".//{%s}row" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main"):
            vals = []
            first_text = ""
            has_formula = False
            nums = []
            for cell in row.findall("{%s}c" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main"):
                ref = cell.attrib.get("r", "?")
                typ = cell.attrib.get("t", "")
                f = cell.find("{%s}f" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main")
                v = cell.find("{%s}v" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main")
                raw = (v.text or "") if v is not None else ""
                val = shared[int(raw)] if typ == "s" and raw.isdigit() and int(raw) < len(shared) else raw
                if typ == "inlineStr":
                    val = "".join(_texts(cell))
                if val:
                    alltext.append(val)
                vals.append((cell, ref, typ, val, f is not None))
                if f is not None:
                    formula_count += 1
                    has_formula = True
                    if not raw.strip():
                        cached_missing.append("%s!%s" % (sname, ref))
                if typ == "e" or any(e in raw.upper() or e in str(val).upper() for e in ERRORS):
                    errors.append("%s!%s" % (sname, ref))
                if re.match(r"^[A-Z]+", ref) and typ != "s" and re.match(r"^-?\d+(?:\.\d+)?$", str(val)):
                    col = re.match(r"^[A-Z]+", ref).group(0)
                    numeric_cols.setdefault(col, 0)
                    numeric_cols[col] += 1
                    nums.append(val)
            for cell, ref, typ, val, isformula in vals:
                colm = re.match(r"^[A-Z]+", ref)
                if colm and typ in ("str", "inlineStr", "s") and re.match(r"^[-+]?\d[\d.,]*$", str(val)) and numeric_cols.get(colm.group(0), 0):
                    text_numbers.append("%s!%s" % (sname, ref))
                if not first_text and typ in ("str", "inlineStr", "s"):
                    first_text = str(val)
            if first_text and re.search(r"^(total|subtotal|jumlah|grand total|pajak|tax|ppn)\b", first_text, re.I) and nums and not has_formula:
                typed_totals.append("%s row %s" % (sname, row.attrib.get("r", "?")))
            data.extend(vals)
    nonempty = any(str(v).strip() for _, _, _, v, _ in data)
    rep.fact("sheets", len(sheets))
    rep.fact("cells", len(data))
    rep.fact("formulas", formula_count)
    rep.ok("xlsx_sheets", "Workbook has nonempty sheets", bool(sheets) and nonempty, "No sheet contains cell content")
    rep.ok("xlsx_errors", "No spreadsheet error cells or cached error values", not errors, "Errors: " + ", ".join(errors))
    has_numbers = any(re.match(r"^-?\d+(?:\.\d+)?$", str(v)) for _, _, _, v, _ in data)
    rep.soft("xlsx_formulas", "Workbook with numbers contains formulas",
             not (has_numbers and formula_count == 0), "Found %d formulas" % formula_count)
    rep.soft("xlsx_cached", "Formulas have cached values", not cached_missing,
             "Uncached formulas: " + ", ".join(cached_missing))
    rep.soft("xlsx_hardcoded_totals", "Total rows use formulas", not typed_totals,
             "Hardcoded totals: " + ", ".join(typed_totals))
    rep.soft("xlsx_text_numbers", "Numeric-looking strings are not mixed into numeric columns",
             not text_numbers, "Text numbers: " + ", ".join(text_numbers))
    if opts.get("recalc", False):
        _recalc(rep, path, opts, errors)
    else:
        rep.info("xlsx_recalc", "NOT_RUN: recalculation was not requested")
    _common(rep, " ".join(alltext))
    z.close()
def _xlsx_empty(rep):
    for k, v in (("sheets", 0), ("cells", 0), ("formulas", 0)):
        rep.fact(k, v)
    rep.ok("xlsx_sheets", "Workbook has nonempty sheets", False, "No sheet contains cell content")
    rep.ok("xlsx_errors", "No spreadsheet error cells or cached error values", True)
    rep.soft("xlsx_formulas", "Workbook with numbers contains formulas", True)
    rep.soft("xlsx_cached", "Formulas have cached values", True)
    rep.soft("xlsx_hardcoded_totals", "Total rows use formulas", True)
    rep.soft("xlsx_text_numbers", "Numeric-looking strings are not mixed into numeric columns", True)
    rep.info("xlsx_recalc", "NOT_RUN: no workbook to recalculate")
    _common(rep, "")
def _recalc(rep, path, opts, old_errors):
    exe = opts.get("soffice") or shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        rep.info("xlsx_recalc", "NOT_RUN: LibreOffice not found")
        return
    tmp = tempfile.mkdtemp(prefix="eesx-recalc-")
    try:
        copy = os.path.join(tmp, os.path.basename(path))
        shutil.copy2(path, copy)
        args = [exe, "--headless", "--convert-to", "xlsx", "--outdir", tmp, copy]
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=120, check=False)
        out = os.path.join(tmp, os.path.basename(path))
        if p.returncode != 0 or not os.path.isfile(out):
            rep.fail("xlsx_recalc", "LibreOffice recalculation failed", (p.stderr or p.stdout).decode("utf-8", "replace")[:300])
            return
        zz = _zip(out)
        errs = []
        if zz:
            for n in zz.namelist():
                if n.startswith("xl/worksheets/") and n.endswith(".xml"):
                    rt = _xml(_entry(zz, n))
                    if rt is not None:
                        for c in rt.findall(".//{%s}c" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main"):
                            v = c.find("{%s}v" % "http://schemas.openxmlformats.org/spreadsheetml/2006/main")
                            if c.attrib.get("t") == "e" or (v is not None and (v.text or "").upper() in ERRORS):
                                errs.append(n + "!" + c.attrib.get("r", "?"))
            zz.close()
        rep.ok("xlsx_recalc", "LibreOffice recalculation produced no spreadsheet errors", not errs, "Errors after recalc: " + ", ".join(errs))
    except (OSError, subprocess.TimeoutExpired) as e:
        rep.fail("xlsx_recalc", "LibreOffice recalculation failed", str(e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
def _md(rep, path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeError) as e:
        _parse_fail(rep, "Cannot read Markdown file: %s" % e)
        text = None
    if text is None:
        text = ""
    else:
        rep.ok("parse", "Markdown file is readable", True)
    _common(rep, text)
    lines = text.splitlines()
    levels = [len(m.group(1)) for line in lines if (m := re.match(r"^(#{1,6})\s+", line))]
    skipped = any(b > a + 1 for a, b in zip(levels, levels[1:]))
    rep.ok("md_heading_order", "Markdown heading levels do not skip downward", not skipped, "Heading levels: %s" % levels)
    badlinks = []
    for m in re.finditer(r"\[[^]]+\]\(([^)]+)\)", text):
        target = m.group(1).split("#", 1)[0].split("?", 1)[0]
        if target and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) and not os.path.exists(os.path.join(os.path.dirname(path), target)):
            badlinks.append(target)
    rep.ok("md_links", "Relative Markdown links point to existing files", not badlinks, "Missing targets: " + ", ".join(badlinks))
    h1 = sum(1 for x in levels if x == 1)
    rep.soft("md_h1", "Markdown has exactly one level-1 heading", h1 == 1, "Found %d level-1 headings" % h1)
    rep.fact("words", _words(text))
    rep.fact("headings", len(levels))
def _pdf(rep, path):
    info = shutil.which("pdfinfo")
    txt = shutil.which("pdftotext")
    if not info or not txt:
        rep.info("parse", "NOT_RUN: poppler tools not found")
        rep.info("pdf_pages", "NOT_RUN: poppler tools not found")
        rep.info("pdf_text", "NOT_RUN: poppler tools not found")
        rep.info("pdf_title", "NOT_RUN: poppler tools not found")
        return
    try:
        pi = subprocess.run([info, path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
        out = pi.stdout.decode("utf-8", "replace")
        pm = re.search(r"^Pages:\s*(\d+)", out, re.M)
        pages = int(pm.group(1)) if pm else 0
        tm = re.search(r"^Title:\s*(.*)$", out, re.M)
        title = tm.group(1).strip() if tm else ""
        pt = subprocess.run([txt, path, "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
        body = pt.stdout.decode("utf-8", "replace")
        rep.ok("parse", "PDF utilities read the file", pi.returncode == 0 and pt.returncode == 0)
        rep.fact("pages", pages)
        rep.fact("words", _words(body))
        rep.ok("pdf_pages", "PDF contains at least one page", pages > 0, "Found %d pages" % pages)
        rep.soft("pdf_text", "PDF has a text layer", bool(body.strip()), "Text layer is empty; this may be an image-only PDF")
        rep.soft("pdf_title", "PDF metadata contains a title", bool(title), "Title field is empty")
        _common(rep, body)
    except (OSError, subprocess.TimeoutExpired) as e:
        _parse_fail(rep, "PDF tools could not read the file: %s" % e)
        rep.ok("pdf_pages", "PDF contains at least one page", False)
        rep.soft("pdf_text", "PDF has a text layer", False)
        rep.soft("pdf_title", "PDF metadata contains a title", False)
def check_doc(path, opts=None):
    opts = dict(opts or {})
    rep = Report("doc", path)
    ext = os.path.splitext(str(path))[1].lower()
    if ext == ".docx":
        _docx(rep, path, opts)
    elif ext == ".pptx":
        _pptx(rep, path, opts)
    elif ext == ".xlsx":
        _xlsx(rep, path, opts)
    elif ext == ".md":
        _md(rep, path)
    elif ext == ".pdf":
        _pdf(rep, path)
    else:
        rep.fail("parse", "Unsupported file extension: %s" % ext)
    return rep
