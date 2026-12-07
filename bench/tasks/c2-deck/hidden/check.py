import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.shapes import PP_PLACEHOLDER

KEY_PATH = os.path.join(os.path.dirname(__file__), "key", "key.json")


def row(rows, name, ok, detail):
    rows.append({"id": "c2-deck." + name, "name": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:600]})


def run_pdf(path):
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return None, "LibreOffice is not installed"
    temp = tempfile.mkdtemp(prefix="c2-lo-")
    out = os.path.join(temp, "out")
    profile = os.path.join(temp, "profile")
    os.mkdir(out)
    args = [exe, "--headless", "-env:UserInstallation=file://" + profile,
            "--convert-to", "pdf", "--outdir", out, path]
    try:
        proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        shutil.rmtree(temp, ignore_errors=True)
        return None, "LibreOffice conversion failed: %s" % exc
    pdf = os.path.join(out, os.path.splitext(os.path.basename(path))[0] + ".pdf")
    if proc.returncode != 0 or not os.path.isfile(pdf):
        detail = (proc.stderr or proc.stdout).decode("utf-8", "replace")[:300]
        shutil.rmtree(temp, ignore_errors=True)
        return None, "LibreOffice conversion failed: " + detail
    final = tempfile.mktemp(suffix=".pdf", prefix="c2-result-")
    shutil.copy2(pdf, final)
    shutil.rmtree(temp, ignore_errors=True)
    return final, "LibreOffice conversion succeeded"


def title_shape(slide):
    for shape in slide.shapes:
        if not getattr(shape, "is_placeholder", False):
            continue
        try:
            if shape.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                return shape
        except (ValueError, AttributeError):
            continue
    return None


def shape_words(shape):
    return len(re.findall(r"\b[\w][\w'./%-]*\b", getattr(shape, "text", "") or ""))


def units(slide):
    """Text units of a slide: (paragraphs, centre of the box) for each text shape, one unit for each table row."""
    out = []

    def walk(shapes):
        for shape in shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                walk(shape.shapes)
                continue
            if getattr(shape, "has_table", False):
                for rowx in shape.table.rows:
                    text = " ".join((cell.text or "") for cell in rowx.cells)
                    if text.strip():
                        out.append(([" ".join(text.split())], None))
                continue
            text = getattr(shape, "text", "") or ""
            paras = [" ".join(p.split()) for p in text.splitlines() if p.strip()]
            if paras:
                try:
                    centre = (shape.left + shape.width / 2.0, shape.top + shape.height / 2.0)
                except Exception:
                    centre = None
                out.append((paras, centre))
    walk(slide.shapes)
    return out


# The distinctive words of the three recommendations, in the order of the key, in Indonesian or in English.
REC_WORDS = [
    [["minimum", "bahan"], ["minimum", "material"]],
    [["perawatan", "preset"], ["maintenance", "preset"]],
    [["persetujuan", "gambar"], ["approval", "drawing"]],
]


def names(text, index):
    low = text.lower()
    return any(all(w in low for w in alt) for alt in REC_WORDS[index])


def paired(slide, index, recs):
    """True when recommendation `index` stands with its own cost on this slide: in one paragraph or table row,
    in the paragraphs that follow its name inside one text box, at the same position of a name list and a cost
    list, or in the cost box that is nearest to its name box. A cost of another recommendation does not count."""
    cost = recs[index][1]
    costs = [c for _, c in recs]
    others = [i for i in range(len(recs)) if i != index]
    us = units(slide)
    for paras, _centre in us:
        for i, p in enumerate(paras):
            if not names(p, index) or any(names(p, o) for o in others):
                continue
            here = [c for c in costs if c in p]
            if here:
                if here == [cost]:
                    return True
                continue
            for q in paras[i + 1:]:
                if any(names(q, o) for o in others):
                    break
                found = [c for c in costs if c in q]
                if found:
                    if found == [cost]:
                        return True
                    break
    for paras, _centre in us:
        position = [i for i, p in enumerate(paras) if names(p, index)]
        if len(paras) < 2 or len(position) != 1 or any(names(paras[position[0]], o) for o in others):
            continue
        for cparas, _ccentre in us:
            if cparas is not paras and len(cparas) == len(paras) and [c for c in costs if c in cparas[position[0]]] == [cost]:
                return True
    single = [(paras, centre) for paras, centre in us if centre and sum(c in " ".join(paras) for c in costs) == 1]
    for paras, centre in us:
        text = " ".join(paras)
        if not centre or not names(text, index) or any(names(text, o) for o in others) or any(c in text for c in costs):
            continue
        if single:
            near = min(single, key=lambda u: (u[1][0] - centre[0]) ** 2 + (u[1][1] - centre[1]) ** 2)
            if cost in " ".join(near[0]):
                return True
    return False


def scrap_visual(slide):
    """(a native table or chart is present, both scrap values are shown in it, the table cell texts)."""
    present = False
    cells = []
    numbers = []
    for shape in slide.shapes:
        if getattr(shape, "has_table", False):
            present = True
            cells.extend((cell.text or "") for rowx in shape.table.rows for cell in rowx.cells)
        elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
            present = True
            try:
                for plot in shape.chart.plots:
                    for series in plot.series:
                        numbers.extend(float(v) for v in series.values if v is not None)
            except Exception:
                pass
    text = " ".join(cells)

    def shown(value):
        return any(abs(n - value) < 1e-6 or abs(n * 100.0 - value) < 1e-6 for n in numbers)
    return present, ("6.8%" in text and "3.1%" in text) or (shown(6.8) and shown(3.1)), cells


# Words that show the topic of a slide when its title does not use the keyword of the report heading.
TOPIC_WORDS = {
    1: r"ringkas|ikhtisar|sekilas|gambaran|rangkuman|garis besar|intisari|sorotan|summary|overview|highlight",
    2: r"hasil|capaian|kinerja|pencapaian|realisasi|pendapatan|tepat waktu|result|performance|achievement|revenue|on time|progress|metrics|key figures|figures|outcomes",
    3: r"terlambat|keterlambatan|tertunda|penundaan|hambatan|kendala|delay|molor",
    6: r"langkah|berikutnya|selanjutnya|tindak lanjut|rencana aksi|ke depan|next step|action plan|roadmap|plan|priorities|actions|follow-up",
}


def topics_by_content(slides):
    if len(slides) != 7:
        return False
    key = json.load(open(KEY_PATH, encoding="utf-8"))
    full = []
    for slide in slides:
        text = " ".join(" ".join(paras) for paras, _centre in units(slide))
        try:
            text += " " + (slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else "")
        except Exception:
            pass
        full.append(text.lower())
    if "bengkel rupa cnc" not in full[0]:
        return False
    for index, pattern in TOPIC_WORDS.items():
        if not re.search(pattern, full[index]):
            return False
    present, shown, _cells = scrap_visual(slides[4])
    if not (present and shown):
        return False
    return all(paired(slides[5], i, key["recommendations"]) for i in range(len(key["recommendations"])))


def main(work):
    rows = []
    path = os.path.join(work, "deck.pptx")
    row(rows, "pptx_exists", os.path.isfile(path), "deck.pptx exists")
    prs = None
    try:
        prs = Presentation(path)
        row(rows, "pptx_opens", True, "Presentation opened")
    except Exception as exc:
        row(rows, "pptx_opens", False, "Presentation did not open: %s" % exc)
    slides = list(prs.slides) if prs else []
    row(rows, "slide_count", len(slides) == 7, "Found %d slides" % len(slides))
    ratio_ok = bool(prs) and abs((prs.slide_width / float(prs.slide_height)) - (16.0 / 9.0)) < 0.01
    row(rows, "widescreen", ratio_ok, "Slide ratio: %.3f" % (prs.slide_width / float(prs.slide_height) if prs else 0))
    expected_topics = ["Tinjauan", "Ringkasan", "Hasil", "Keterlambatan", "Scrap", "Rekomendasi", "Langkah"]
    titles = []
    missing_titles = []
    for slide in slides:
        shape = title_shape(slide)
        title = shape.text.strip() if shape else ""
        titles.append(title)
        if not title:
            missing_titles.append(str(len(titles)))
    topic_ok = len(titles) == 7 and all(expected_topics[i].lower() in titles[i].lower() for i in range(7))
    # Erratum E10: the statement names the topics in English and fixes no title wording. When the keyword rule above
    # does not hold, the order is read from the content of all seven slides (text on the slide and speaker notes).
    try:
        topic_ok = topic_ok or topics_by_content(slides)
    except Exception:
        pass
    row(rows, "slide_topics", topic_ok, "Titles: %s" % titles)
    row(rows, "titles_nonempty", not missing_titles and len(titles) == 7, "Slides without a non-empty title: %s" % missing_titles)
    row(rows, "titles_unique", bool(slides) and len(set(titles)) == len(titles) and all(titles), "Titles must be unique")
    over = []
    explicit_sizes = []
    all_text = []
    for number, slide in enumerate(slides, 1):
        title = title_shape(slide)
        words = 0
        for shape in slide.shapes:
            text = getattr(shape, "text", "") or ""
            all_text.append(text)
            if shape is not title:
                words += shape_words(shape)
            if getattr(shape, "has_text_frame", False):
                for paragraph in shape.text_frame.paragraphs:
                    for run in paragraph.runs:
                        if run.font.size is not None:
                            explicit_sizes.append((number, run.font.size.pt))
            if getattr(shape, "has_table", False):
                for rowx in shape.table.rows:
                    for cell in rowx.cells:
                        all_text.append(cell.text or "")
                        for paragraph in cell.text_frame.paragraphs:
                            for run in paragraph.runs:
                                if run.font.size is not None:
                                    explicit_sizes.append((number, run.font.size.pt))
        if words > 60:
            over.append("%d:%d" % (number, words))
    row(rows, "word_limit", bool(slides) and not over, "Slides over 60 words outside title: %s" % over)
    tiny = ["%d:%.1f" % x for x in explicit_sizes if x[1] < 18]
    row(rows, "font_size", bool(slides) and not tiny, "Explicit runs below 18 pt: %s" % tiny)
    key = json.load(open(KEY_PATH, encoding="utf-8"))
    missing_numbers = [x for x in key["numbers"] if not any(x in text for text in all_text)]
    row(rows, "key_numbers", not missing_numbers, "Missing exact values: %s" % missing_numbers)
    scrap_ok, scrap_shown, scrap_values = scrap_visual(slides[4]) if len(slides) >= 5 else (False, False, [])
    row(rows, "scrap_visual", scrap_ok, "Slide 5 has a native table or chart")
    # Erratum E18: the statement allows a table or a chart. The values of a native chart are read from its series.
    row(rows, "scrap_values", scrap_shown, "Slide 5 visual values: %s" % scrap_values)
    rec_missing = []
    joined = " ".join(all_text)
    for index, (name, cost) in enumerate(key["recommendations"]):
        # Erratum E11: wording may differ from the report, but each recommendation must stand with its own cost.
        if not any(paired(slide, index, key["recommendations"]) for slide in slides):
            rec_missing.append(name)
    row(rows, "recommendations", not rec_missing, "Missing recommendations or costs: %s" % rec_missing)
    notes_bad = []
    for number, slide in enumerate(slides, 1):
        try:
            text = slide.notes_slide.notes_text_frame.text
        except Exception:
            text = ""
        if len(re.findall(r"\b\w+\b", text)) < 15:
            notes_bad.append(str(number))
    row(rows, "speaker_notes", bool(slides) and not notes_bad, "Slides with fewer than 15 note words: %s" % notes_bad)
    empty = []
    for number, slide in enumerate(slides, 1):
        for shape in slide.shapes:
            if getattr(shape, "is_placeholder", False) and not (getattr(shape, "text", "") or "").strip() and not getattr(shape, "has_table", False):
                empty.append(str(number))
    row(rows, "empty_placeholders", bool(slides) and not empty, "Empty placeholders: %s" % sorted(set(empty)))
    prompts = [x for x in ("Click to add", "Klik untuk") if x.lower() in joined.lower()]
    row(rows, "prompt_text", bool(slides) and not prompts, "Prompt text matches: %s" % prompts)
    pdf, pdf_detail = run_pdf(path) if os.path.isfile(path) else (None, "deck.pptx is missing")
    row(rows, "pdf_convert", pdf is not None, pdf_detail)
    pages = 0
    if pdf:
        try:
            exe = shutil.which("pdfinfo") or "pdfinfo"
            proc = subprocess.run([exe, pdf], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
            match = re.search(rb"^Pages:\s*(\d+)", proc.stdout, re.M)
            pages = int(match.group(1)) if match else 0
        except (OSError, subprocess.TimeoutExpired):
            pages = 0
    row(rows, "pdf_pages", pages == 7, "Converted PDF pages: %d" % pages)
    if pdf:
        try: os.unlink(pdf)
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
        rows = [{"id": "c2-deck.internal", "name": "internal", "status": "FAIL", "detail": str(exc)}]
    result = {"task": "c2-deck", "rows": rows, "passed": sum(x["status"] == "PASS" for x in rows), "total": len(rows)}
    with open(args.out, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    print("c2-deck: %d/%d checks passed" % (result["passed"], result["total"]))


if __name__ == "__main__":
    cli()
