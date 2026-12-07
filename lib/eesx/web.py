"""Static checks for self-contained HTML design pages."""
import html.parser
import os
import re
import colorsys
from eesx.core import Report, num
try:
    from eesx import css
except Exception:
    import importlib.util
    _p = os.path.join(os.path.dirname(__file__), "css.py")
    _s = importlib.util.spec_from_file_location("eesx_css", _p)
    css = importlib.util.module_from_spec(_s); _s.loader.exec_module(css)

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
class Node(object):
    def __init__(self, tag, attrs=None, parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs or []), parent
        self.children, self.text, self.style = [], "", {}
    def descendants(self):
        for c in self.children:
            yield c; yield from c.descendants()

class Parser(html.parser.HTMLParser):
    def __init__(self):
        html.parser.HTMLParser.__init__(self, convert_charrefs=True)
        self.root = Node("#document"); self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        n = Node(tag.lower(), attrs, self.stack[-1]); self.stack[-1].children.append(n)
        if tag.lower() not in VOID: self.stack.append(n)
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs); self.handle_endtag(tag)
    def handle_endtag(self, tag):
        tag = tag.lower()
        for i in range(len(self.stack)-1, 0, -1):
            if self.stack[i].tag == tag:
                self.stack = self.stack[:i]; return
    def handle_data(self, data): self.stack[-1].text += data

def all_nodes(root): return list(root.descendants())
def first(root, tag): return next((n for n in all_nodes(root) if n.tag == tag), None)
def text_content(n): return n.text + "".join(text_content(c) for c in n.children)
def elem_path(n):
    bits=[]
    while n and n.tag != "#document":
        x=n.tag
        if n.attrs.get("id"): x += "#" + n.attrs["id"]
        elif n.attrs.get("class"): x += "." + n.attrs["class"].split()[0]
        bits.append(x); n=n.parent
    return "/".join(reversed(bits))
def attr(n, name): return n.attrs.get(name, n.attrs.get(name.lower()))

def selector_parts(s):
    s=s.strip(); parts=[]; cur=""; depth=0; comb=None
    for c in s:
        if c in "[(:": depth += 1
        elif c in "]):": depth=max(0,depth-1)
        if depth==0 and c==">":
            if cur.strip(): parts.append((comb,cur.strip())); cur=""
            comb=">"
        elif depth==0 and c.isspace():
            if cur.strip(): parts.append((comb,cur.strip())); cur=""
            if comb is None: comb=" "
        else: cur+=c
    if cur.strip(): parts.append((comb,cur.strip()))
    return parts

def simple_match(n, s):
    if n.tag == "#document": return False
    if re.search(r":(?!root\b)[\w-]+|::", s): return False
    if ":root" in s:
        if n.tag != "html": return False
        s=s.replace(":root","")
    m=re.match(r"^([\w*-]+)?",s)
    typ=m.group(1) if m else ""
    if typ and typ != "*" and typ.lower()!=n.tag: return False
    for ident in re.findall(r"#([\w-]+)",s):
        if n.attrs.get("id") != ident: return False
    classes=(n.attrs.get("class","").split())
    for cl in re.findall(r"\.([\w-]+)",s):
        if cl not in classes: return False
    for a, op, val in re.findall(r"\[([\w:-]+)\s*(?:(=)\s*[\"']?([^\]\"']+)[\"']?)?\]",s):
        if a not in n.attrs: return False
        if op and n.attrs.get(a) != val: return False
    return True

def matches(n, selector):
    parts=selector_parts(selector)
    if not parts or not simple_match(n,parts[-1][1]): return False
    cur=n
    for i in range(len(parts)-1,0,-1):
        comb=parts[i][0] or " "
        want=parts[i-1][1]
        if comb==">": cur=cur.parent; ok=cur is not None and simple_match(cur,want)
        else:
            cur=cur.parent; ok=False
            while cur and cur.tag!="#document":
                if simple_match(cur,want): ok=True; break
                cur=cur.parent
        if not ok: return False
    return True

def specificity(s):
    return (len(re.findall(r"#[\w-]+",s)), len(re.findall(r"[.\[]",s))+len(re.findall(r":root",s)), len(re.findall(r"(?:^|[ >])([a-zA-Z][\w-]*)",s)))

def _load(path):
    if os.path.isdir(path): path=os.path.join(path,"index.html")
    with open(path,"r",encoding="utf-8") as f: return path,f.read()

def _styles(page, root):
    rules=[]; specials=[]; media=[]; literals=[]
    order=0
    for n in all_nodes(root):
        if n.tag=="style":
            a,b,c,d=css.parse_css(n.text); rules += [(x,y,order+i) for i,(x,y) in enumerate(a)]; specials+=b; media+=c; literals+=d; order+=len(a)
        if n.tag=="link" and (attr(n,"rel") or "").lower()=="stylesheet":
            href=attr(n,"href") or ""
            if not re.match(r"^[a-z]+://",href,re.I):
                try:
                    with open(os.path.join(os.path.dirname(page),href),"r",encoding="utf8") as f: a,b,c,d=css.parse_css(f.read())
                    rules += [(x,y,order+i) for i,(x,y) in enumerate(a)]; specials+=b; media+=c; literals+=d; order+=len(a)
                except (OSError,UnicodeError): pass
    return rules,specials,media,literals

def _custom(rules, root):
    out={}
    for sel,ds,_ in rules:
        if any(x.strip().lower() in (":root","html","body") for x in css.split_top(sel,",")):
            for k,v in ds:
                if k.startswith("--"): out[k]=v
    return out

def _style_node(n,rules,custom):
    got={}; winners={}
    for sel,ds,order in rules:
        for one in css.split_top(sel,","):
            if not matches(n,one): continue
            sp=specificity(one)
            for k,v in ds:
                key=(sp,order)
                if k not in winners or key>=winners[k]: got[k]=v; winners[k]=key
    style_parts = n.attrs.get("style", "").split(";") if n.attrs.get("style") else []
    for k, v in [x.split(":", 1) for x in style_parts if ":" in x]:
        got[k.strip().lower()] = v.strip()
    return {k:css.substitute_var(v,custom) for k,v in got.items()}

def _gradient_stops(v):
    if not v:
        return []
    m = re.search(r"(?:linear|radial)-gradient\([^)]*\)", v, re.I)
    if not m:
        return []
    out = []
    for stop in re.findall(r"#[0-9a-f]{3,8}|(?:rgb|rgba|hsl|hsla)\([^)]*\)|\b[a-z]+\b", m.group(0), re.I):
        col = css.parse_color(stop)
        if col is not None:
            out.append(col)
    return out

def _gradient_color(v):
    stops = _gradient_stops(v)
    return stops[0] if stops else None

def _media_blocks(text, needle):
    blocks = []
    for match in re.finditer(r"@media\s*([^\{]+)\{", text, re.I):
        if needle.lower() not in match.group(1).lower():
            continue
        depth = 1
        pos = match.end()
        while pos < len(text) and depth:
            if text[pos] == "{": depth += 1
            elif text[pos] == "}": depth -= 1
            pos += 1
        blocks.append(text[match.end():pos - 1])
    return blocks

def _computed(root,rules,custom):
    def rec(n,parent):
        raw=_style_node(n,rules,custom)
        inherited=parent["inherited"] if parent else {"color":"#000000","font-size":"16px","font-weight":"400"}
        color=raw.get("color",inherited["color"]); fs=raw.get("font-size",inherited["font-size"]); fw=raw.get("font-weight",inherited["font-weight"])
        if fs in ("small","medium","large"): fs={"small":"13.333px","medium":"16px","large":"18px"}[fs]
        try:
            base=parent["font_px"] if parent else 16.0
            if fs.endswith("rem"): font_px=float(fs[:-3])*16
            elif fs.endswith("em"): font_px=float(fs[:-2])*base
            elif fs.endswith("%"): font_px=float(fs[:-1])*base/100
            elif fs.endswith("px"): font_px=float(fs[:-2])
            else: font_px=base
        except (ValueError,AttributeError): font_px=parent["font_px"] if parent else 16.0
        inherited={"color":color,"font-size":str(font_px)+"px","font-weight":fw}
        bgv=raw.get("background-color") or raw.get("background")
        own=css.parse_color(bgv) if bgv else _gradient_color(bgv)
        approximate=bool(bgv and own is None and ("gradient" in bgv or "url(" in bgv))
        under=parent["background"] if parent else (1,1,1,1)
        if own is not None: bg=css.composite(own,under)
        else: bg=under
        n.style = {"raw": raw, "color": css.parse_color(color), "color_raw": color,
                    "background": bg, "bg_raw": bgv,
                    "gradient_stops": _gradient_stops(bgv),
                    "approx": approximate or (parent["approx"] if parent else False),
                    "font_px": font_px, "weight": fw, "inherited": inherited,
                    "visible": raw.get("display", "") != "none" and raw.get("visibility", "") != "hidden"}
        for c in n.children: rec(c,n.style)
    rec(root,None)

def _interactive(n): return n.tag in ("button","a","input","select","textarea")
def _unavailable(rep, msg):
    ids = ("lang", "title", "viewport", "h1", "heading_order", "landmarks",
           "img_alt", "form_labels", "button_names", "placeholder_text",
           "external", "contrast", "focus", "motion", "tokens", "fonts",
           "font_size", "responsive", "touch_targets", "ai_slop", "table_semantics")
    for cid in ids:
        rep.info(cid, msg)

def check_web(path, opts=None):
    opts = opts or {}
    min_con = float(opts.get("min_contrast", 4.5)); large_con = float(opts.get("large_contrast", 3))
    max_fonts = int(opts.get("max_fonts", 2)); min_font = float(opts.get("min_font_px", 12))
    allow = bool(opts.get("allow_external", False))
    rep=Report("web",path); root=Node("#document"); page_path=path
    try: page_path,text=_load(path)
    except (OSError,UnicodeError) as e:
        rep.fail("parse","HTML file cannot be read",str(e));
        _unavailable(rep,"not checked because HTML could not be parsed")
        return rep
    if not text.strip():
        rep.fail("parse","HTML file is empty"); _unavailable(rep,"not checked because HTML is empty"); return rep
    p=Parser()
    try: p.feed(text); root=p.root
    except Exception as e:
        rep.fail("parse","HTML could not be parsed",str(e)); _unavailable(rep,"not checked because HTML could not be parsed"); return rep
    nodes = all_nodes(root); html = first(root, "html"); body = first(root, "body")
    rules, specials, media, literals = _styles(page_path, root)
    custom = _custom(rules, root); _computed(root, rules, custom)
    rep.fact("elements",len(nodes)); rep.fact("custom_properties",len(custom))
    rep.ok("parse","HTML has html and body content",bool(html and body and text_content(body).strip()),"missing html/body content")
    rep.ok("lang","html has a lang attribute",bool(html and attr(html,"lang")),"add lang to html")
    title=first(root,"title"); rep.ok("title","page has a non-empty title",bool(title and text_content(title).strip()),"add a non-empty title")
    metas=[n for n in nodes if n.tag=="meta" and (attr(n,"name") or "").lower()=="viewport"]; mv=(attr(metas[0],"content") if metas else "")
    badvp=bool(re.search(r"user-scalable\s*=\s*no",mv,re.I) or re.search(r"maximum-scale\s*=\s*(?:0|1(?:\.\d*)?)\b",mv,re.I))
    rep.ok("viewport", "viewport meta is usable", bool(mv) and not badvp,
           "add viewport width=device-width, initial-scale=1 (and do not disable scaling)")
    hs = [n for n in nodes if re.match(r"^h[1-6]$", n.tag)]; h1 = [n for n in hs if n.tag == "h1"]
    rep.ok("h1", "document has exactly one h1", len(h1) == 1, "found %d h1 elements" % len(h1))
    levels = [int(n.tag[1]) for n in hs]; skipped = any(b - a > 1 for a, b in zip(levels, levels[1:]))
    jump = next(((a, b) for a, b in zip(levels, levels[1:]) if b - a > 1), (0, 0))
    rep.ok("heading_order", "heading levels do not skip", not skipped,
           "heading level skips from h%d to h%d" % jump)
    has_main = any(n.tag == "main" or (attr(n, "role") or "").lower() == "main" for n in nodes)
    missing_landmarks = [tag for tag in ("header", "nav", "footer")
                        if not any(n.tag == tag or (attr(n, "role") or "").lower() == tag for n in nodes)]
    if not has_main:
        missing = ["main"] + missing_landmarks
        rep.fail("landmarks", "page has no main landmark", "missing: " + ", ".join(missing))
    elif missing_landmarks:
        rep.warn("landmarks", "page has a main landmark", "missing: " + ", ".join(missing_landmarks))
    else:
        rep.ok("landmarks", "page has main, header, nav and footer landmarks", True)
    imgs = [n for n in nodes if n.tag == "img"]; svgs = [n for n in nodes if n.tag == "svg"]
    badimg = [elem_path(n) for n in imgs if "alt" not in n.attrs]
    badsvg = [elem_path(n) for n in svgs if not (attr(n, "aria-label") or attr(n, "aria-labelledby")
                                                    or attr(n, "aria-hidden") == "true"
                                                    or (attr(n, "role") or "").lower() in ("presentation", "none")
                                                    or first(n, "title"))]
    if badimg or badsvg:
        details = []
        if badimg: details.append("images: " + ", ".join(badimg[:8]))
        if badsvg: details.append("svg: " + ", ".join(badsvg[:8]))
        rep.fail("img_alt", "images and SVG content have text alternatives", "; ".join(details))
    else: rep.ok("img_alt","images and inline SVG content have text alternatives",True)
    forms=[]
    for n in nodes:
        if n.tag in ("input","select","textarea") and not (n.tag=="input" and (attr(n,"type") or "").lower() in ("hidden","submit","button","reset")):
            wrapped=False; x=n.parent
            while x:
                if x.tag=="label": wrapped=True; break
                x=x.parent
            labelled = attr(n, "aria-label") or attr(n, "aria-labelledby")
            labelled = labelled or (attr(n, "id") and any(attr(l, "for") == attr(n, "id")
                                                        for l in nodes if l.tag == "label"))
            if not (labelled or wrapped): forms.append(elem_path(n))
    rep.ok("form_labels","form controls have accessible labels",not forms,", ".join(forms[:8]))
    nameless=[]
    for n in nodes:
        if n.tag=="button" or (n.tag=="a" and attr(n,"href") is not None):
            named = text_content(n).strip() or attr(n, "aria-label") or attr(n, "title")
            named = named or any(attr(x, "title") for x in n.descendants())
            if not named: nameless.append(elem_path(n))
    rep.ok("button_names","buttons and links have names",not nameless,", ".join(nameless[:8]))
    low=text.lower(); pats=[]
    for term in ("lorem ipsum","todo","tbd","placeholder text","your text here"):
        if term in low: pats.append(term)
    for n in nodes:
        if n.tag=="a" and "example.com" in (attr(n,"href") or "").lower(): pats.append("example.com link")
        if n.tag in ("img", "source") and re.search(
                r"placeholder|via\.placeholder|picsum|unsplash\.it", attr(n, "src") or "", re.I):
            pats.append("placeholder image")
    rep.ok("placeholder_text","no placeholder copy or image sources",not pats,", ".join(sorted(set(pats))))
    hosts=[]
    for n in nodes:
        for key in ("src","href"):
            v=attr(n,key) or ""
            if n.tag=="a": continue
            m=re.match(r"https?://([^/]+)",v,re.I)
            asset = (n.tag == "link" and "stylesheet" in (attr(n, "rel") or "").lower())
            asset = asset or n.tag in ("script", "img", "source")
            asset = asset or (n.tag == "link" and "font" in (attr(n, "as") or "").lower())
            if m and asset: hosts.append(m.group(1))
    for raw in [n.text for n in nodes if n.tag=="style"]:
        hosts.extend(re.findall(r"url\(\s*[\"']?https?://([^/\"')]+)", raw or "", re.I))
    ext=sorted(set(hosts)); rep.fact("external_hosts",ext)
    if ext and not allow: rep.fail("external","page has no remote asset dependencies","remote assets: "+", ".join(ext))
    elif ext: rep.warn("external","remote asset dependencies are allowed by options","remote assets: "+", ".join(ext))
    else: rep.ok("external","page has no remote asset dependencies",True)
    checked=0; offenders=[]; uncertain=[]; unresolved=0; lowest=None
    for n in nodes:
        if not n.text.strip() or not n.style.get("visible",True): continue
        checked += 1; fg = n.style["color"]; bg = n.style["background"]
        effective_fg = css.composite(fg, bg) if fg is not None and bg is not None else fg
        ratio = css.contrast(effective_fg, bg)
        large = n.style["font_px"] >= 24 or (n.style["font_px"] >= 18.66 and
                 str(n.style["weight"]).isdigit() and int(n.style["weight"]) >= 700)
        stops = n.style.get("gradient_stops", [])
        if stops:
            stop_ratios = [css.contrast(css.composite(fg, stop), stop) for stop in stops]
            ratio = min([ratio] + [x for x in stop_ratios if x is not None])
        approximate = bool(stops) or n.style.get("approx")
        if ratio is None or n.style.get("color_raw", "").strip().lower() in ("currentcolor", ""):
            unresolved += 1
            uncertain.append("%s %s/%s unresolved" % (elem_path(n), css.rgba_hex(effective_fg), css.rgba_hex(bg)))
            continue
        lowest = ratio if lowest is None else min(lowest, ratio)
        lim = large_con if large else min_con
        if ratio < lim:
            item = "%s %s on %s ratio %s%s" % (elem_path(n), css.rgba_hex(fg), css.rgba_hex(bg),
                                                 num(ratio, 2), " approximate" if approximate else "")
            if approximate:
                uncertain.append(item)
            else:
                offenders.append(item)
    rep.fact("text_elements_checked", checked)
    rep.fact("lowest_contrast", None if lowest is None else round(lowest, 3))
    rep.fact("unresolved_colors", unresolved)
    if offenders:
        rep.fail("contrast", "contrast checked for %d text elements; %d need attention" % (checked, len(offenders)),
                 "; ".join((offenders + uncertain)[:8]))
    elif uncertain:
        rep.warn("contrast", "contrast checked for %d text elements; %d pairs are approximate or unresolved" % (checked, len(uncertain)),
                 "; ".join(uncertain[:8]))
    else: rep.ok("contrast","contrast checked for %d text elements"%checked,True)
    allcss = "\n".join([h + "{" + ";".join(k + ":" + v for k, v in d) + "}"
                           for h, d, _ in rules])
    pseudo_focus = bool(re.search(r":focus(?:-visible)?", allcss))
    removes = bool(re.search(r"outline\s*:\s*(?:none|0)\b", allcss, re.I))
    replacement = bool(re.search(r":focus(?:-visible)?[^{}]*\{[^}]*(?:outline|box-shadow|border)", allcss, re.I))
    if removes and not replacement: rep.fail("focus","CSS removes focus outlines without a visible replacement")
    elif any(_interactive(n) for n in nodes) and not pseudo_focus: rep.warn("focus","interactive elements have no focus or focus-visible CSS rule")
    else: rep.ok("focus","focus indication is present",True)
    has_motion = bool(re.search(r"(?:animation|transition)\s*:", allcss, re.I))
    reduced_blocks = _media_blocks("\n".join(n.text for n in nodes if n.tag == "style"), "prefers-reduced-motion")
    reduced_off = any(re.search(r"(?:animation|transition)(?:-duration)?\s*:\s*(?:none|0(?:s|ms)|0\.01ms)\b", b, re.I)
                      for b in reduced_blocks)
    motionbad = has_motion and (not reduced_off)
    rep.soft("motion", "motion has a reduced-motion path", not motionbad,
             "add prefers-reduced-motion with animation/transition disabled")
    literal = set(x.lower() for x in literals if not x.lower().startswith("var("))
    rep.fact("literal_colors", len(literal))
    rep.soft("tokens", "colour tokens are defined", len(custom) >= 4 and len(literal) <= 8,
             "custom properties=%d, literal colours=%d" % (len(custom), len(literal)))
    fonts=[]
    for _,ds,_ in rules:
        for k,v in ds:
            if k=="font-family":
                f=v.split(",")[0].strip().strip("'\"").lower()
                if f and f not in ("serif","sans-serif","monospace","cursive","fantasy","system-ui","ui-sans-serif","ui-serif"): fonts.append(f)
    fonts = sorted(set(fonts)); rep.fact("font_families", fonts)
    rep.soft("fonts", "font family count is within limit", len(fonts) <= max_fonts,
             "found %d, limit %d" % (len(fonts), max_fonts))
    tiny=[elem_path(n) for n in nodes if n.text.strip() and n.style.get("font_px",16)<min_font]; body_px=body.style.get("font_px",16) if body else 16
    if tiny: rep.fail("font_size","text is below %.1fpx"%min_font,"; ".join(tiny[:8]))
    elif body_px<14: rep.warn("font_size","body text is below 14px","body %.1fpx"%body_px)
    else: rep.ok("font_size","text sizes meet the minimum",True)
    fluid = bool(re.search(r"@media[^{}]*(?:width|min-width|max-width)", "\n".join(media), re.I) or
                  re.search(r"flex-wrap|auto-fit|minmax\(|clamp\(|max-width\s*:[^;]*%", allcss, re.I))
    rep.soft("responsive", "page includes responsive layout hints", fluid,
             "no width media query or fluid layout hint")
    small = []; tiny_targets = []
    for n in nodes:
        styled_link = n.tag == "a" and ("button" in (attr(n, "class") or "") or "btn" in (attr(n, "class") or ""))
        if n.tag in ("button", "input") or styled_link:
            v = n.style["raw"].get("height") or n.style["raw"].get("min-height")
            if v and re.match(r"^[0-9.]+px$", v):
                px = float(v[:-2])
                if px < 24: tiny_targets.append(elem_path(n))
                elif px < 44: small.append(elem_path(n))
    if tiny_targets:
        rep.fail("touch_targets", "touch targets are below 24px", ", ".join(tiny_targets[:8]))
    elif small:
        rep.warn("touch_targets", "touch targets are below 44px", ", ".join(small[:8]))
    else:
        rep.ok("touch_targets", "touch targets meet the 44px recommendation", True)
    ai=[]; icon_count=0
    for n in nodes:
        if n.tag in ("button","h1","h2","h3","h4","h5","h6","li") and any(ord(c)>0x1f000 and ord(c)<0x1fb00 for c in n.text): icon_count+=1
    if icon_count>=3: ai.append("emoji icons")
    if "background-clip: text" in allcss: ai.append("gradient text")
    for gv in re.findall(r"(?:linear|radial)-gradient\([^)]*\)",allcss,re.I):
        stops=re.findall(r"#[0-9a-f]{3,8}|(?:rgb|rgba|hsl|hsla)\([^)]*\)|\b(?:purple|blue|pink|magenta|violet)\b",gv,re.I)
        hsv=[]
        for stop in stops:
            cc=css.parse_color(stop)
            if cc is not None: hsv.append(__import__("colorsys").rgb_to_hsv(*cc[:3]))
        if any(250/360.0 <= h <= 320/360.0 and sat>.4 for h,sat,_ in hsv): ai.append("purple or blue-pink gradient"); break
    if len(re.findall(r"backdrop-filter\s*:",allcss))>3 or len(re.findall(r"text-shadow\s*:",allcss))>5: ai.append("glow or blur overuse")
    if "\u2014" in text or "\u2013" in text: ai.append("dash punctuation")
    for parent in nodes:
        kids=[x for x in parent.children if x.attrs.get("class")]
        for i,x in enumerate(kids):
            same=[z for z in kids if z.attrs.get("class")==x.attrs.get("class")]
            card = all(any(q.tag == "p" for q in z.children) and
                        any(q.tag in ("h2", "h3", "h4") for q in z.children) and
                        ("icon" in text_content(z).lower() or any(q.tag == "svg" for q in z.children))
                        for z in same)
            if len(same) >= 3 and card:
                ai.append("repeated icon-card siblings"); break
        if "repeated icon-card siblings" in ai: break
    rep.soft("ai_slop","copy and styling avoid common generated-design patterns",not ai,"patterns: "+", ".join(ai))
    tables = [n for n in nodes if n.tag == "table"]
    badtables = [elem_path(n) for n in tables if not any(x.tag == "th" for x in n.descendants())]
    rep.soft("table_semantics", "tables have header cells", not badtables,
             "tables without th: " + ", ".join(badtables[:8]))
    rep.fact("images", len(imgs)); rep.fact("forms", sum(1 for n in nodes if n.tag in ("input", "select", "textarea")))
    return rep
