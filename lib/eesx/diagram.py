"""Static checks for standalone SVG diagrams."""
import re
import xml.etree.ElementTree as ET
from eesx.core import Report, num

def local(tag): return tag.rsplit("}", 1)[-1]
def val(e, key, default=None): return e.attrib.get(key, default)
def numv(value, default=0.0):
    try:
        return float(str(value).replace("px", "").strip())
    except (TypeError, ValueError):
        return default

def style_value(e, name, inherited=None):
    for item in (val(e, "style", "").split(";")):
        if ":" in item and item.split(":", 1)[0].strip().lower() == name:
            return item.split(":", 1)[1].strip()
    return val(e, name, inherited)

def parse_transform(value):
    if not value:
        return 0.0, 0.0, False
    bad = bool(re.search(r"(?:scale|rotate|skew|matrix)\s*\(", value, re.I))
    match = re.search(r"translate\s*\(\s*([-+.\d]+)(?:\s*[, ]\s*([-+.\d]+))?", value, re.I)
    return (numv(match.group(1)) if match else 0.0,
            numv(match.group(2)) if match and match.group(2) else 0.0, bad)

def numbers(value):
    return [numv(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", value or "")]

def path_points(d):
    """Return endpoints for an SVG path; curved endpoints are chord approximations."""
    tokens = re.findall(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", d or "")
    counts = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
    x = y = 0.0; start = (0.0, 0.0); command = None; i = 0; out = []; approximate = False
    while i < len(tokens):
        if re.match(r"[A-Za-z]", tokens[i]):
            command = tokens[i]; i += 1
            if command.upper() == "Z":
                x, y = start; out.append((x, y)); command = None; continue
        if not command or command.upper() not in counts:
            return [], True
        upper = command.upper(); relative = command.islower(); count = counts[upper]
        if count == 0: continue
        if i + count > len(tokens) or any(re.match(r"[A-Za-z]", t) for t in tokens[i:i + count]):
            return out, True
        vals = [float(t) for t in tokens[i:i + count]]; i += count
        if upper == "M" or upper == "L" or upper == "T":
            nx, ny = vals[-2], vals[-1]
            if relative: nx += x; ny += y
        elif upper == "H":
            nx, ny = vals[0] + (x if relative else 0), y
        elif upper == "V":
            nx, ny = x, vals[0] + (y if relative else 0)
        else:
            nx, ny = vals[-2], vals[-1]
            if relative: nx += x; ny += y
            approximate = True
        x, y = nx, ny; out.append((x, y))
        if upper == "M":
            start = (x, y); command = "l" if relative else "L"
    return out, approximate

def shape_box(e, tx=0.0, ty=0.0):
    tag = local(e.tag)
    if tag == "rect":
        x, y = numv(val(e, "x")) + tx, numv(val(e, "y")) + ty
        return x, y, x + numv(val(e, "width")), y + numv(val(e, "height"))
    if tag == "circle":
        x, y, r = numv(val(e, "cx")) + tx, numv(val(e, "cy")) + ty, numv(val(e, "r"))
        return x - r, y - r, x + r, y + r
    if tag == "ellipse":
        x, y = numv(val(e, "cx")) + tx, numv(val(e, "cy")) + ty
        rx, ry = numv(val(e, "rx")), numv(val(e, "ry"))
        return x - rx, y - ry, x + rx, y + ry
    if tag in ("polygon", "polyline"):
        pts = numbers(val(e, "points"))
        pairs = list(zip(pts[0::2], pts[1::2]))
    elif tag == "path":
        pairs, _ = path_points(val(e, "d", ""))
    else:
        return None
    if not pairs:
        return None
    xs = [p[0] + tx for p in pairs]; ys = [p[1] + ty for p in pairs]
    return min(xs), min(ys), max(xs), max(ys)

def edge_points(e, tx=0.0, ty=0.0):
    tag = local(e.tag)
    if tag == "line":
        pts = [(numv(val(e, "x1")), numv(val(e, "y1"))),
               (numv(val(e, "x2")), numv(val(e, "y2")))]
        return [(x + tx, y + ty) for x, y in pts], False
    if tag == "polyline":
        pts = numbers(val(e, "points")); return [(x + tx, y + ty) for x, y in zip(pts[0::2], pts[1::2])], False
    if tag == "path":
        pts, approximate = path_points(val(e, "d", ""))
        return [(x + tx, y + ty) for x, y in pts], approximate
    return [], False

def contains(box, x, y): return box[0] <= x <= box[2] and box[1] <= y <= box[3]
def contains_box(a, b): return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]
def overlap(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))

def segment_hits_rect(a, b, rect):
    dx, dy = b[0] - a[0], b[1] - a[1]; p = (-dx, dx, -dy, dy)
    q = (a[0] - rect[0], rect[2] - a[0], a[1] - rect[1], rect[3] - a[1])
    lo, hi = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0:
            if qi < 0: return False
        else:
            ratio = qi / pi
            if pi < 0: lo = max(lo, ratio)
            else: hi = min(hi, ratio)
            if lo > hi: return False
    return lo < hi and hi > 0 and lo < 1

def marker(e):
    return bool(val(e, "marker-end") or val(e, "marker-start") or
                re.search(r"marker-(?:end|start)\s*:", val(e, "style", ""), re.I))

def check_diagram(path, opts=None):
    opts = opts or {}; minimum = float(opts.get("min_font", 11)); char_width = float(opts.get("char_width", .56)); pad = float(opts.get("pad", 4))
    required_nodes, required_edges = opts.get("nodes"), opts.get("edges")
    rep = Report("diagram", path)
    try:
        root = ET.parse(path).getroot()
        if local(root.tag) != "svg": raise ValueError("root is not svg")
    except (OSError, ET.ParseError, ValueError) as error:
        rep.fail("parse", "SVG is not well-formed with an svg root", str(error))
        ids = ("viewbox", "accessible", "external", "font_size", "transforms",
               "node_overlap", "text_fit", "in_view", "required_nodes", "required_edges",
               "edge_through_node", "arrows")
        for cid in ids:
            rep.info(cid, "not checked because SVG could not be parsed")
        return rep
    viewbox = numbers(val(root, "viewBox")); has_viewbox = len(viewbox) >= 4 and viewbox[2] > 0 and viewbox[3] > 0
    rep.ok("parse", "SVG is well-formed with an svg root", True)
    rep.ok("viewbox", "SVG has a positive viewBox", has_viewbox, "add viewBox=\"min-x min-y width height\"")
    title = next((e for e in root if local(e.tag) == "title" and (e.text or "").strip()), None)
    desc = next((e for e in root if local(e.tag) == "desc" and (e.text or "").strip()), None)
    if title is None and not val(root, "aria-label"):
        rep.fail("accessible", "SVG has neither title nor aria-label", "add title or aria-label")
    elif desc is None and val(root, "role") != "img":
        rep.warn("accessible", "SVG lacks desc and role=img", "add desc or role=img")
    else: rep.ok("accessible", "SVG has an accessible name and description", True)
    remote = []
    for element in root.iter():
        href = val(element, "href") or val(element, "{http://www.w3.org/1999/xlink}href") or ""
        if re.match(r"https?://", href, re.I) or local(element.tag) == "script": remote.append(local(element.tag))
    rep.ok("external", "SVG has no remote assets or scripts", not remote, "remote/script elements: " + ", ".join(remote[:8]))
    records = []; bad_transforms = []
    def walk(element, tx=0.0, ty=0.0, inherited_font=16.0):
        dx, dy, bad = parse_transform(val(element, "transform")); tx += dx; ty += dy
        if bad: bad_transforms.append(local(element.tag))
        font = numv(style_value(element, "font-size", inherited_font), inherited_font)
        records.append((element, tx, ty, font))
        for child in list(element): walk(child, tx, ty, font)
    walk(root)
    if bad_transforms:
        rep.warn("transforms", "non-translate transforms make geometry approximate", ", ".join(bad_transforms[:12]))
    else: rep.ok("transforms", "all transforms are translate or absent", True)
    shape_tags = ("rect", "circle", "ellipse", "polygon", "polyline", "path")
    direct_shapes = [(e, shape_box(e, tx, ty)) for e, tx, ty, _ in records if local(e.tag) in shape_tags]
    nodes = []
    for e, tx, ty, _ in records:
        if val(e, "data-node"):
            box = shape_box(e, tx, ty)
            if box is None and local(e.tag) == "g":
                box = next((b for child, b in direct_shapes if child in list(e.iter()) and b is not None), None)
            if box is not None: nodes.append((e, box))
    texts = [(e, tx, ty, font) for e, tx, ty, font in records if local(e.tag) == "text"]
    edge_records = [(e, tx, ty) for e, tx, ty, _ in records if val(e, "data-edge")]
    geometry_edges = [(e, tx, ty) for e, tx, ty in edge_records if local(e.tag) in ("line", "polyline", "path")]
    rep.fact("width", viewbox[2] if has_viewbox else None); rep.fact("height", viewbox[3] if has_viewbox else None)
    rep.fact("nodes", len(nodes)); rep.fact("edges", len(edge_records)); rep.fact("texts", len(texts))
    rep.fact("min_font", min((x[3] for x in texts), default=16))
    tiny = [local(e.tag) for e, _, _, font in texts if font < minimum]
    rep.ok("font_size", "text font sizes meet minimum", not tiny, "text font below %.1f: %s" % (minimum, ", ".join(tiny[:8])))
    if not has_viewbox or bad_transforms:
        reason = "skipped: missing viewBox" if not has_viewbox else "skipped: transform"
        for cid in ("node_overlap", "text_fit", "in_view", "edge_through_node"): rep.info(cid, reason)
    else:
        candidates = nodes or [(e, b) for e, b in direct_shapes if b is not None]
        backgrounds = [e for e, b in candidates if (b[2] - b[0]) * (b[3] - b[1]) >= .9 * viewbox[2] * viewbox[3]]
        candidates = [(e, b) for e, b in candidates if e not in backgrounds]; overlaps = []
        for index, (first_e, first_b) in enumerate(candidates):
            for second_e, second_b in candidates[index + 1:]:
                if overlap(first_b, second_b) > 1 and not contains_box(first_b, second_b) and not contains_box(second_b, first_b):
                    overlaps.append((val(first_e, "data-node") or local(first_e.tag), val(second_e, "data-node") or local(second_e.tag)))
        rep.ok("node_overlap", "nodes do not overlap", not overlaps, "overlap: " + ", ".join("%s/%s" % x for x in overlaps[:8]))
        fit = []
        for element, tx, ty, font in texts:
            x, y = numv(val(element, "x")) + tx, numv(val(element, "y")) + ty
            longest = max([len((element.text or "").strip())] + [len((c.text or "").strip()) for c in element if local(c.tag) == "tspan"])
            width = char_width * font * longest + 2 * pad
            boxes = [b for _, b in direct_shapes if contains(b, x, y)]
            if boxes and width > min(b[2] - b[0] for b in boxes) + 1e-9: fit.append("text width %s exceeds rect" % num(width, 1))
        rep.soft("text_fit", "text fits its containing rectangles", not fit, "; ".join(fit[:8]))
        outside = [local(e.tag) for e, b in direct_shapes if b and
                   (b[0] < viewbox[0] or b[1] < viewbox[1] or
                    b[2] > viewbox[0] + viewbox[2] or b[3] > viewbox[1] + viewbox[3])]
        for e, tx, ty, _ in texts:
            x, y = numv(val(e, "x")) + tx, numv(val(e, "y")) + ty
            if not (viewbox[0] <= x <= viewbox[0] + viewbox[2] and viewbox[1] <= y <= viewbox[1] + viewbox[3]): outside.append("text")
        rep.ok("in_view", "geometry lies inside the viewBox", not outside, "outside elements: " + ", ".join(outside[:8]))
        through = []
        for element, tx, ty in geometry_edges:
            points, approximate = edge_points(element, tx, ty); edge_id = val(element, "data-edge", "")
            for start, end in zip(points, points[1:]):
                for node, box in nodes:
                    node_id = val(node, "data-node", "")
                    if node_id not in edge_id.split("->") and segment_hits_rect(start, end, box):
                        through.append(edge_id + " through " + node_id + (" approximate" if approximate else ""))
        if geometry_edges: rep.soft("edge_through_node", "edges do not pass through unrelated nodes", not through, "; ".join(through[:8]))
        else: rep.info("edge_through_node", "no tagged geometric edges; check skipped")
    found_nodes = [val(e, "data-node") for e, _ in nodes]; missing_nodes = [x for x in (required_nodes or []) if x not in found_nodes]
    if required_nodes is None: rep.info("required_nodes", "node ids found", "ids: " + ", ".join(sorted(found_nodes)))
    else: rep.ok("required_nodes", "required nodes are present", not missing_nodes, "missing: " + ", ".join(missing_nodes))
    found_edges = [val(e, "data-edge") for e, _, _ in edge_records]; missing_edges = [x for x in (required_edges or []) if x not in found_edges]
    if required_edges is None: rep.info("required_edges", "edge ids found", "ids: " + ", ".join(sorted(found_edges)))
    else: rep.ok("required_edges", "required edges are present", not missing_edges, "missing: " + ", ".join(missing_edges))
    unmarked = [val(e, "data-edge") for e, _, _ in edge_records if val(e, "data-undirected") != "true" and not marker(e)]
    if not edge_records: rep.info("arrows", "no tagged edges to check")
    else: rep.soft("arrows", "all directed edges have arrow markers", not unmarked, "unmarked edges: " + ", ".join(unmarked[:8]))
    return rep
