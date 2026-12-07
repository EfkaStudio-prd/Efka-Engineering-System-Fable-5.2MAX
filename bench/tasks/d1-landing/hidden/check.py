import argparse
import html.parser
import json
import os
import re
import sys

sys.path.insert(0, os.environ.get("EES_LIB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "lib"))
from eesx import web

TASK = "d1-landing"

class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {"tag": "#document", "attrs": {}, "children": [], "text": "", "parent": None}
        self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        n = {"tag": tag.lower(), "attrs": dict(attrs), "children": [], "text": "", "parent": self.stack[-1]}
        self.stack[-1]["children"].append(n)
        if tag.lower() not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(n)
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if len(self.stack) > 1 and self.stack[-1]["tag"] == tag.lower():
            self.stack.pop()
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i]["tag"] == tag.lower():
                self.stack = self.stack[:i]
                return
    def handle_data(self, data):
        self.stack[-1]["text"] += data

def walk(n):
    for c in n["children"]:
        yield c
        yield from walk(c)

def text(n):
    return n["text"] + "".join(text(c) for c in n["children"])

def nodes(root, tag=None):
    xs = list(walk(root))
    return [x for x in xs if tag is None or x["tag"] == tag]

def kit_row(report, cid):
    for row in report.rows:
        if row["id"] == "web." + cid:
            return row
    return None

def add(rows, check, ok, detail):
    rows.append({"id": TASK + "." + check, "name": check.replace("_", " "), "status": "PASS" if ok else "FAIL", "detail": str(detail)})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    path = os.path.join(args.work, "index.html")
    rows = []
    source = ""
    root = None
    report = None
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read()
        parser = P()
        parser.feed(source)
        root = parser.root
        report = web.check_web(path, {"max_fonts": 2, "min_font_px": 12})
    except Exception as e:
        detail = "cannot parse index.html: " + str(e)
        add(rows, "file_parse", False, detail)
        failed_checks = [
            "self_contained_size", "lang", "title", "viewport", "one_h1", "heading_order", "landmarks",
            "form_labels", "form_contract", "accessible_names", "media_alt", "contrast", "focus", "reduced_motion",
            "responsive", "touch_targets", "font_families", "no_placeholders", "brief_copy", "whatsapp_link"
        ]
        for cid in failed_checks:
            add(rows, cid, False, "not checked because index.html could not be parsed")
        return write(args.out, rows)

    parse_row = kit_row(report, "parse")
    add(rows, "file_parse", bool(parse_row and parse_row["status"] == "PASS"), "HTML parsed by the web checker")
    remote_asset = []
    for n in nodes(root):
        a = n["attrs"]
        for k in ("src", "href"):
            v = a.get(k, "")
            if re.match(r"https?://", v, re.I) and (n["tag"] in ("img", "source", "script", "link") or k == "src"):
                remote_asset.append(v)
    remote_asset += re.findall(r"url\(\s*['\"]?https?://[^)]+", source, re.I)
    size_ok = len(source.encode("utf-8")) <= 200 * 1024 and not remote_asset
    add(rows, "self_contained_size", size_ok, "%d bytes; remote asset URLs: %d" % (
        len(source.encode("utf-8")), len(remote_asset)))
    kit_checks = [("lang", "lang"), ("title", "title"), ("viewport", "viewport"), ("heading_order", "heading_order"),
                  ("form_labels", "form_labels"), ("accessible_names", "button_names"), ("contrast", "contrast"),
                  ("focus", "focus"), ("font_families", "fonts")]
    for cid, label in kit_checks:
        r = kit_row(report, label)
        add(rows, cid, bool(r and r["status"] == "PASS"), (r or {}).get("detail", "web checker row missing"))
    hs = nodes(root)
    h1_count = sum(1 for n in hs if n["tag"] == "h1")
    add(rows, "one_h1", h1_count == 1, "h1 count: %d" % h1_count)
    landmark_tags = {"header", "nav", "main", "footer"}
    present = sorted({n["tag"] for n in hs} & landmark_tags)
    add(rows, "landmarks", set(present) == landmark_tags, "landmarks found: " + ", ".join(present))
    key_path = os.path.join(os.path.dirname(__file__), "key", "brief.json")
    try:
        with open(key_path, encoding="utf-8") as f:
            key = json.load(f)
        body_text = text(root)
        facts = [key["tagline"], *key["services"], *key["service_descriptions"], *key["prices"],
                 key["address"], key["whatsapp_display"], key["hours"], *key["testimonials"]]
        missing = [x for x in facts if x not in body_text]
        add(rows, "brief_copy", not missing, "missing facts: " + ", ".join(missing))
    except Exception as e:
        add(rows, "brief_copy", False, "answer key unavailable: " + str(e))
    controls = [n for n in hs if n["tag"] in ("input", "select", "textarea") and
                n["attrs"].get("type", "").lower() not in ("hidden", "submit", "button", "reset")]
    names = {n["attrs"].get("name") for n in controls}
    services = key.get("services", []) if isinstance(locals().get("key"), dict) else []
    selects = [n for n in controls if n["tag"] == "select" and n["attrs"].get("name") == "service"]
    options = {n["text"].strip() for s in selects for n in s["children"] if n["tag"] == "option"}
    form_ok = names == {"name", "whatsapp", "service", "message"} and len(selects) == 1 and set(services).issubset(options)
    add(rows, "form_contract", form_ok, "control names=%s; service options=%d" % (sorted(names), len(options)))
    bad_media = []
    for n in hs:
        if n["tag"] == "img" and "alt" not in n["attrs"]:
            bad_media.append("img without alt")
        if n["tag"] == "svg" and not (n["attrs"].get("aria-hidden") == "true" or
                n["attrs"].get("aria-label") or any(c["tag"] == "title" and text(c).strip() for c in n["children"])):
            bad_media.append("svg without alternative")
    add(rows, "media_alt", not bad_media, "; ".join(bad_media) or "all media alternatives present")
    all_css = "\n".join(text(n) for n in hs if n["tag"] == "style")
    needs_motion_rule = bool(re.search(r"(?:animation|transition)\s*:", all_css, re.I))
    reduced = bool(re.search(r"@media\s*\([^)]*prefers-reduced-motion", all_css, re.I))
    add(rows, "reduced_motion", (not needs_motion_rule) or reduced,
        "motion rule=%s; reduced-motion=%s" % (needs_motion_rule, reduced))
    add(rows, "responsive", bool(re.search(r"@media[^{}]*(?:max-width|min-width|width)", all_css, re.I)),
        "width-based media query present")
    small = []
    for n in hs:
        if n["tag"] == "button" or (n["tag"] == "a" and re.search(r"\b(?:button|btn|cta)\b", n["attrs"].get("class", ""), re.I)):
            raw = n.get("_raw", "")
            # The page's CSS is checked structurally: each button-like class must declare 44px or more.
            if n["tag"] == "button" and not re.search(
                    r"(?:button|\.button)[^{]*\{[^}]*min-height\s*:\s*(?:4[4-9]|[5-9]\d|\d{3,})px",
                    all_css, re.I | re.S):
                small.append("button")
            if n["tag"] == "a" and not re.search(
                    r"\.button[^}]*min-height\s*:\s*(?:4[4-9]|[5-9]\d|\d{3,})px", all_css, re.I | re.S):
                small.append("link")
    add(rows, "touch_targets", not small, "button-like controls below 44px: " + ", ".join(small))
    low = source.lower()
    bad_terms = [x for x in ("lorem ipsum", "todo", "tbd", "placeholder text", "your text here") if x in low]
    add(rows, "no_placeholders", not bad_terms, "placeholder terms: " + ", ".join(bad_terms))
    links = [n for n in hs if n["tag"] == "a"]
    wa_url = "https://wa.me/" + (key.get("whatsapp_digits", "") if isinstance(locals().get("key"), dict) else "")
    # Erratum E16: the statement fixes the form https://wa.me/<digits> only, so the number as printed in the brief
    # (digits only) is accepted beside the international form.
    wa_local = "https://wa.me/" + "".join(ch for ch in str(key.get("whatsapp_display", "")) if ch.isdigit())
    wa = [n for n in links if n["attrs"].get("href") in (wa_url, wa_local)]
    add(rows, "whatsapp_link", bool(wa) and key.get("whatsapp_display", "") in text(wa[0]),
        "matching WhatsApp links: %d" % len(wa))
    return write(args.out, rows)

def write(path, rows):
    out = {"task": TASK, "rows": rows, "passed": sum(x["status"] == "PASS" for x in rows), "total": len(rows)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=True, separators=(",", ":"))
    print("%s: %d/%d checks passed" % (TASK, out["passed"], out["total"]))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
