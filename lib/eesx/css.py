"""Small, dependency-free CSS and colour helpers for EES checks."""
import colorsys
import re

NAMED = {
    "black":"#000000", "silver":"#c0c0c0", "gray":"#808080", "grey":"#808080", "white":"#ffffff",
    "maroon":"#800000", "red":"#ff0000", "purple":"#800080", "fuchsia":"#ff00ff", "green":"#008000",
    "lime":"#00ff00", "olive":"#808000", "yellow":"#ffff00", "navy":"#000080", "blue":"#0000ff",
    "teal":"#008080", "aqua":"#00ffff", "orange":"#ffa500", "aliceblue":"#f0f8ff", "rebeccapurple":"#663399",
    "transparent":"#00000000", "pink":"#ffc0cb", "brown":"#a52a2a", "cyan":"#00ffff", "magenta":"#ff00ff",
    "coral":"#ff7f50", "gold":"#ffd700", "indigo":"#4b0082", "ivory":"#fffff0", "khaki":"#f0e68c",
    "lavender":"#e6e6fa", "beige":"#f5f5dc", "tomato":"#ff6347", "salmon":"#fa8072", "plum":"#dda0dd",
    "violet":"#ee82ee", "turquoise":"#40e0d0", "darkblue":"#00008b", "darkgreen":"#006400", "lightgray":"#d3d3d3",
    "lightgrey":"#d3d3d3", "darkgray":"#a9a9a9", "darkgrey":"#a9a9a9", "whitesmoke":"#f5f5f5", "seagreen":"#2e8b57",
}

def split_top(s, sep):
    out, start, depth, quote = [], 0, 0, ""
    for i, c in enumerate(s):
        if quote:
            if c == quote and (i == 0 or s[i-1] != "\\"):
                quote = ""
        elif c in "'\"": quote = c
        elif c in "([{": depth += 1
        elif c in ")]}": depth = max(0, depth - 1)
        elif c == sep and depth == 0:
            out.append(s[start:i].strip()); start = i + 1
    out.append(s[start:].strip())
    return [x for x in out if x]

def strip_comments(s):
    return re.sub(r"/\*.*?\*/", "", s, flags=re.S)

def declarations(body):
    out = []
    for part in split_top(body, ";"):
        if ":" not in part: continue
        k, v = part.split(":", 1)
        if k.strip(): out.append((k.strip().lower(), v.strip()))
    return out

def parse_css(text, media_ok=True):
    """Return (rules, keyframes/font-face text, media features, literal colours)."""
    text = strip_comments(text)
    rules, special, media_features, literals = [], [], [], []
    def walk(src, enabled=True):
        i = 0
        while i < len(src):
            b = src.find("{", i)
            if b < 0: break
            head = src[i:b].strip()
            depth, j, quote = 1, b + 1, ""
            while j < len(src) and depth:
                c = src[j]
                if quote:
                    if c == quote and src[j-1] != "\\": quote = ""
                elif c in "'\"": quote = c
                elif c == "{": depth += 1
                elif c == "}": depth -= 1
                j += 1
            body = src[b+1:j-1]
            if head.lower().startswith("@media") or head.lower().startswith("@supports"):
                low = head.lower(); media_features.append(head)
                bad = "print" in low or "prefers-color-scheme" in low
                walk(body, enabled and not bad)
            elif head.lower().startswith("@keyframes") or head.lower().startswith("@font-face"):
                special.append((head, body))
            elif enabled and not head.startswith("@"):
                ds = declarations(body)
                rules.append((head, ds))
                for k, v in ds:
                    if k not in ("--x",) and (k.startswith("--") is False):
                        pattern = (r"(?:#[0-9a-fA-F]{3,8}\b|(?:rgb|rgba|hsl|hsla)"
                                   r"\([^)]*\)|\b(?:" + "|".join(NAMED) + r")\b)")
                        literals.extend(re.findall(pattern, v, re.I))
            i = j
    walk(text, media_ok)
    return rules, special, media_features, literals

def _num(s, pct=False):
    s = s.strip()
    try:
        if s.endswith("%"): return max(0.0, min(1.0 if pct else 255.0, float(s[:-1]) / (1 if pct else 100)))
        return float(s) / (100.0 if pct else 1.0)
    except ValueError: return None

def parse_color(value):
    """Return RGBA floats, or None for a colour this static parser cannot resolve."""
    if not value: return None
    v = value.strip().lower()
    if v in NAMED: v = NAMED[v]
    if v.startswith("#"):
        h = v[1:]
        if len(h) in (3, 4): h = "".join(c*2 for c in h)
        if len(h) not in (6, 8) or not re.match(r"^[0-9a-f]+$", h): return None
        try: return tuple(int(h[i:i+2], 16)/255.0 for i in range(0, len(h), 2)) + ((1.0,) if len(h)==6 else ())
        except ValueError: return None
    m = re.match(r"^(rgba?|hsla?)\((.*)\)$", v, re.S)
    if not m: return None
    typ, inside = m.group(1), m.group(2)
    parts = re.split(r"\s*[,/]\s*|\s+", inside.strip())
    parts = [x for x in parts if x]
    if typ.startswith("rgb"):
        if len(parts) < 3: return None
        vals = [_num(x, False) for x in parts[:3]]
        if any(x is None for x in vals): return None
        vals = [x if x <= 1 else x / 255.0 for x in vals]
        a = _num(parts[3], True) if len(parts) > 3 else 1.0
        return tuple(max(0,min(1,x)) for x in vals) + (1.0 if a is None else max(0,min(1,a)),)
    if len(parts) < 3: return None
    try:
        h = float(parts[0].rstrip("deg")) % 360 / 360.0
        sat = float(parts[1].rstrip("%")) / 100.0
        lig = float(parts[2].rstrip("%")) / 100.0
        rgb = colorsys.hls_to_rgb(h, lig, sat)
        a = _num(parts[3], True) if len(parts) > 3 else 1.0
        return rgb + (1.0 if a is None else max(0,min(1,a)),)
    except (ValueError, TypeError): return None

def rgba_hex(c):
    if c is None: return "unresolved"
    return "#%02x%02x%02x" % tuple(round(max(0,min(1,x))*255) for x in c[:3])

def composite(fg, bg):
    if fg is None or bg is None: return None
    a = fg[3]
    return tuple(fg[i]*a + bg[i]*(1-a) for i in range(3)) + (1.0,)

def luminance(c):
    vals = []
    for x in c[:3]: vals.append(x/12.92 if x <= .03928 else ((x+.055)/1.055)**2.4)
    return .2126*vals[0] + .7152*vals[1] + .0722*vals[2]

def contrast(a, b):
    if a is None or b is None: return None
    x, y = luminance(a), luminance(b)
    return (max(x,y)+.05)/(min(x,y)+.05)

def substitute_var(value, custom, seen=None):
    if not isinstance(value, str): return value
    seen = set() if seen is None else seen
    pat = re.compile(r"var\(\s*(--[\w-]+)(?:\s*,\s*(.*?))?\s*\)")
    def repl(m):
        key = m.group(1)
        if key in seen: return m.group(2) or ""
        val = custom.get(key)
        if val is None: return m.group(2) or ""
        return substitute_var(val, custom, seen | {key})
    old = None
    while old != value:
        old, value = value, pat.sub(repl, value)
    return value
