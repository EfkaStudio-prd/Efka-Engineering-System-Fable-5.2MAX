"""Small standard-library DXF reader and DXF Clean checker."""
import math
import os
from eesx.core import Report, num


KNOWN = {"LINE", "CIRCLE", "ARC", "LWPOLYLINE", "POLYLINE", "VERTEX", "SEQEND",
         "SPLINE", "ELLIPSE", "TEXT", "MTEXT", "DIMENSION", "HATCH", "INSERT", "POINT",
         "LEADER", "SOLID", "3DFACE"}
WARN_TYPES = {"TEXT", "MTEXT", "DIMENSION", "HATCH", "INSERT", "POINT", "LEADER"}
BAD_TYPES = {"SPLINE", "ELLIPSE", "3DFACE", "SOLID"}


class Drawing(object):
    def __init__(self):
        self.headers = {}
        self.layers = []
        self.entities = []
        self.error = ""
        self.binary = False


def _pairs(text):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) % 2:
        raise ValueError("odd number of DXF lines")
    out = []
    for i in range(0, len(lines), 2):
        try:
            code = int(lines[i].strip())
        except ValueError:
            raise ValueError("invalid group code at line %d" % (i + 1))
        out.append((code, lines[i + 1].strip()))
    return out


def _num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _first(rec, code, default=0.0):
    for c, v in rec:
        if c == code:
            return _num(v, default)
    return default


def _all(rec, code):
    return [_num(v) for c, v in rec if c == code]


def _record_entities(ps):
    ents = []
    i = 0
    while i < len(ps):
        if ps[i][0] != 0:
            i += 1
            continue
        typ = ps[i][1].upper()
        j = i + 1
        while j < len(ps) and ps[j][0] != 0:
            j += 1
        rec = ps[i + 1:j]
        if typ == "POLYLINE":
            verts = []
            flag = int(_first(rec, 70, 0))
            k = j
            while k < len(ps) and ps[k][0] == 0 and ps[k][1].upper() == "VERTEX":
                q = k + 1
                while q < len(ps) and ps[q][0] != 0:
                    q += 1
                vr = ps[k + 1:q]
                verts.append({"x": _first(vr, 10), "y": _first(vr, 20), "z": _first(vr, 30),
                              "bulge": _first(vr, 42, 0.0)})
                k = q
            if k < len(ps) and ps[k][0] == 0 and ps[k][1].upper() == "SEQEND":
                k += 1
                while k < len(ps) and ps[k][0] != 0:
                    k += 1
            e = {"type": typ, "layer": _layer(rec), "closed": bool(flag & 1), "vertices": verts,
                 "flag": flag, "z": _first(rec, 30)}
            # 3D meshes and polyface meshes are recognized but not geometry.
            e["mesh"] = bool(flag & 16 or flag & 32)
            ents.append(e)
            i = k
            continue
        e = {"type": typ, "layer": _layer(rec)}
        if typ == "LINE":
            e.update(x1=_first(rec, 10), y1=_first(rec, 20), z1=_first(rec, 30),
                     x2=_first(rec, 11), y2=_first(rec, 21), z2=_first(rec, 31))
        elif typ == "CIRCLE":
            e.update(cx=_first(rec, 10), cy=_first(rec, 20), cz=_first(rec, 30), r=_first(rec, 40))
        elif typ == "ARC":
            e.update(cx=_first(rec, 10), cy=_first(rec, 20), cz=_first(rec, 30), r=_first(rec, 40),
                     start=_first(rec, 50), end=_first(rec, 51))
        elif typ == "LWPOLYLINE":
            vs = []
            elev = _first(rec, 38, 0.0)
            current = None
            for c, v in rec:
                if c == 10:
                    if current is not None:
                        vs.append(current)
                    current = {"x": _num(v), "y": 0.0, "z": elev, "bulge": 0.0}
                elif current is not None and c == 20:
                    current["y"] = _num(v)
                elif current is not None and c == 42:
                    current["bulge"] = _num(v)
            if current is not None:
                vs.append(current)
            e.update(vertices=vs, closed=bool(int(_first(rec, 70, 0)) & 1), z=elev)
        elif typ in ("POLYLINE", "VERTEX", "SEQEND"):
            pass
        else:
            e["raw"] = rec
        ents.append(e)
        i = j
    return ents


def _layer(rec):
    for c, v in rec:
        if c == 8:
            return v or "0"
    return "0"


def parse_dxf(path):
    d = Drawing()
    try:
        with open(path, "rb") as f:
            raw = f.read()
        if raw.startswith(b"AutoCAD Binary DXF"):
            d.binary = True
            d.error = "binary DXF is not supported"
            return d
        text = raw.decode("latin1")
        ps = _pairs(text)
        sections = []
        i = 0
        while i < len(ps):
            if ps[i] == (0, "SECTION") and i + 1 < len(ps) and ps[i + 1][0] == 2:
                name = ps[i + 1][1].upper()
                j = i + 2
                while j < len(ps) and ps[j] != (0, "ENDSEC"):
                    j += 1
                sections.append((name, ps[i + 2:j]))
                i = j + 1
            else:
                i += 1
        ent_sections = [x for n, x in sections if n == "ENTITIES"]
        if not ent_sections:
            d.error = "ENTITIES section is missing"
            return d
        for name, sp in sections:
            if name == "HEADER":
                j = 0
                while j < len(sp):
                    if sp[j][0] == 9 and j + 1 < len(sp):
                        d.headers[sp[j][1].upper()] = sp[j + 1][1]
                        j += 2
                    else:
                        j += 1
            elif name == "TABLES":
                j = 0
                while j < len(sp):
                    if sp[j][0] == 2 and sp[j][1].upper() == "LAYER":
                        j += 1
                        while j < len(sp) and not (sp[j][0] == 0 and sp[j][1].upper() == "ENDTAB"):
                            if sp[j][0] == 2:
                                d.layers.append(sp[j][1])
                            j += 1
                    j += 1
        d.layers = list(dict.fromkeys(d.layers))
        d.entities = _record_entities(ent_sections[0])
        if not d.entities:
            d.error = "ENTITIES contains no entities"
    except (OSError, UnicodeError, ValueError) as exc:
        d.error = str(exc)
    return d


def _pt(e, first=True):
    return ((e["x1"], e["y1"]) if first else (e["x2"], e["y2"]))


def _bulge_arc(a, b, bulge):
    x1, y1 = a; x2, y2 = b
    chord = math.hypot(x2 - x1, y2 - y1)
    if chord == 0 or bulge == 0:
        return None
    theta = 4.0 * math.atan(bulge)
    half = chord / 2.0
    # signed distance from chord midpoint to center
    h = chord * (1.0 - bulge * bulge) / (4.0 * bulge)
    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    nx, ny = -(y2 - y1) / chord, (x2 - x1) / chord
    cx, cy = mx + nx * h, my + ny * h
    r = math.hypot(cx - x1, cy - y1)
    start = math.atan2(y1 - cy, x1 - cx)
    return {"kind": "arc", "a": a, "b": b, "cx": cx, "cy": cy, "r": r,
            "start": start, "sweep": theta, "bulge": bulge}


def _edges(d):
    out = []
    for ei, e in enumerate(d.entities):
        t = e["type"]
        if t == "LINE":
            out.append({"kind": "line", "a": (e["x1"], e["y1"]), "b": (e["x2"], e["y2"]), "entity": ei})
        elif t == "ARC":
            a = math.radians(e["start"]); b = math.radians(e["end"])
            delta = (e["end"] - e["start"]) % 360.0
            if abs(delta) <= 1e-12: delta = 0.0
            sweep = math.radians(delta)
            out.append({"kind": "arc", "a": (e["cx"] + e["r"] * math.cos(a), e["cy"] + e["r"] * math.sin(a)),
                        "b": (e["cx"] + e["r"] * math.cos(b), e["cy"] + e["r"] * math.sin(b)),
                        "cx": e["cx"], "cy": e["cy"], "r": e["r"], "start": a,
                        "sweep": sweep, "entity": ei})
        elif t == "CIRCLE":
            out.append({"kind": "circle", "cx": e["cx"], "cy": e["cy"], "r": e["r"], "entity": ei})
        elif t in ("LWPOLYLINE", "POLYLINE") and not e.get("mesh"):
            vs = e.get("vertices", [])
            n = len(vs)
            lim = n if e.get("closed") else max(0, n - 1)
            for i in range(lim):
                v, w = vs[i], vs[(i + 1) % n]
                a, b = (v["x"], v["y"]), (w["x"], w["y"])
                ar = _bulge_arc(a, b, v.get("bulge", 0.0))
                tmp = ar or {"kind": "line", "a": a, "b": b}
                tmp["entity"] = ei
                out.append(tmp)
    return out


def bbox(drawing):
    pts = []
    for e in _edges(drawing):
        if e["kind"] == "circle":
            pts += [(e["cx"] - e["r"], e["cy"] - e["r"]), (e["cx"] + e["r"], e["cy"] + e["r"])]
        elif e["kind"] == "arc":
            vals = [e["start"], e["start"] + e["sweep"]]
            for q in (0, math.pi / 2, math.pi, 3 * math.pi / 2):
                if e["sweep"] > 0:
                    travel = (q - e["start"]) % (2 * math.pi)
                else:
                    travel = (e["start"] - q) % (2 * math.pi)
                if travel <= abs(e["sweep"]) + 1e-12:
                    vals.append(q)
            for q in vals:
                pts.append((e["cx"] + e["r"] * math.cos(q), e["cy"] + e["r"] * math.sin(q)))
        else:
            pts.extend([e["a"], e["b"]])
    if not pts:
        return None
    xs, ys = zip(*pts)
    return (min(xs), min(ys), max(xs), max(ys))


def contours(drawing, tol=0.01):
    es = [e for e in _edges(drawing) if e["kind"] != "circle"]
    nodes, adj = _graph(es, tol)
    result = []
    used = set()
    for i, e in enumerate(es):
        if i in used:
            continue
        # trace a component, accepting only degree-two loops
        a, b = nodes[i][0], nodes[i][1]
        comp = set([a]); stack = [a]
        while stack:
            n = stack.pop()
            for j, x in adj.get(n, []):
                if j not in used and j not in comp:
                    comp.add(j); stack.append(j)
        edge_ids = {j for n in comp for j, _ in adj.get(n, [])}
        if edge_ids and all(len(adj.get(n, [])) == 2 for n in comp):
            start = min(edge_ids); current = start; node = nodes[start][0]; points = [ _node_point(node) ]
            while True:
                used.add(current); x = es[current]; n0, n1 = nodes[current]
                other = n1 if node == n0 else n0
                points.append(_node_point(other)); node = other
                options = [j for j, _ in adj.get(node, []) if j not in used]
                if not options:
                    break
                current = min(options)
            result.append(points[:-1] if len(points) > 1 and points[-1] == points[0] else points)
    for e in _edges(drawing):
        if e["kind"] == "circle":
            result.append([(e["cx"] + e["r"], e["cy"]), (e["cx"], e["cy"] + e["r"]),
                           (e["cx"] - e["r"], e["cy"]), (e["cx"], e["cy"] - e["r"])])
    return result


_NODE_POINTS = {}
def _node_point(n):
    return _NODE_POINTS.get(n, n)


def _graph(es, tol):
    global _NODE_POINTS
    _NODE_POINTS = {}
    nodes = []
    points = []
    def intern(p):
        for i, q in enumerate(points):
            if math.hypot(p[0] - q[0], p[1] - q[1]) <= tol:
                return i
        points.append(p); _NODE_POINTS[len(points) - 1] = p
        return len(points) - 1
    adj = {}
    for i, e in enumerate(es):
        a, b = intern(e["a"]), intern(e["b"])
        nodes.append((a, b)); adj.setdefault(a, []).append((i, b)); adj.setdefault(b, []).append((i, a))
    return nodes, adj


def _length(e):
    if e["kind"] == "line":
        return math.hypot(e["b"][0] - e["a"][0], e["b"][1] - e["a"][1])
    if e["kind"] == "circle":
        return 2 * math.pi * abs(e["r"])
    return abs(e["r"] * e["sweep"])


def _coord_values(d):
    vals = []
    zs = []
    for e in d.entities:
        t = e["type"]
        if t == "LINE": vals += [e["x1"], e["y1"], e["x2"], e["y2"]]; zs += [e["z1"], e["z2"]]
        elif t in ("CIRCLE", "ARC"): vals += [e["cx"], e["cy"], e["r"]]; zs += [e.get("cz", 0)]
        elif t in ("LWPOLYLINE", "POLYLINE"):
            for v in e.get("vertices", []): vals += [v["x"], v["y"]]; zs.append(v.get("z", 0))
            zs.append(e.get("z", 0))
        elif "raw" in e:
            vals += [_num(v) for c, v in e["raw"] if c in (10, 11, 12, 13, 20, 21, 22, 23, 30, 31, 32, 33, 38, 40)]
            zs += [_num(v) for c, v in e["raw"] if c in (30, 31, 32, 33, 38)]
    return vals, zs


def _circle_fit(vs):
    # Algebraic least-squares circle, adequate for the poly-circle warning heuristic.
    n = len(vs); sx = sum(v[0] for v in vs); sy = sum(v[1] for v in vs)
    sxx = sum(v[0] * v[0] for v in vs); syy = sum(v[1] * v[1] for v in vs); sxy = sum(v[0] * v[1] for v in vs)
    sxxx = sum(v[0] ** 3 for v in vs); syyy = sum(v[1] ** 3 for v in vs)
    sxxy = sum(v[0] * v[0] * v[1] for v in vs); sxyy = sum(v[0] * v[1] * v[1] for v in vs)
    a11, a12, a22 = sxx - sx * sx / n, sxy - sx * sy / n, syy - sy * sy / n
    b1 = (sxxx + sxyy - (sxx + syy) * sx / n) / 2
    b2 = (sxxy + syyy - (sxx + syy) * sy / n) / 2
    det = a11 * a22 - a12 * a12
    if abs(det) < 1e-14: return None
    cx, cy = (b1 * a22 - b2 * a12) / det, (a11 * b2 - a12 * b1) / det
    r = sum(math.hypot(x - cx, y - cy) for x, y in vs) / n
    return cx, cy, r


def _proper(a, b, c, d):
    def cross(x, y, z): return (y[0] - x[0]) * (z[1] - x[1]) - (y[1] - x[1]) * (z[0] - x[0])
    return cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0


def measure(drawing, tol=0.01):
    """Return deterministic measured geometry facts for a parsed drawing."""
    import importlib.util
    path = __import__("os").path.join(__import__("os").path.dirname(__file__), "dxfm.py")
    spec = importlib.util.spec_from_file_location("eesx_dxfm", path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.measure(drawing, tol)


def check_dxf(path, opts=None):
    opts = opts or {}; tol = float(opts.get("tol", 0.01)); min_seg = float(opts.get("min_seg", 0.05))
    bed = opts.get("bed"); units = opts.get("units", "mm"); allowed = set(opts.get("allow", ()))
    clean = bool(opts.get("clean", False))
    max_intersect = int(opts.get("max_intersect", 1500))
    rep = Report("dxf", path); d = parse_dxf(path); valid = not d.error and not d.binary
    rep.fact("clean_mode", clean)
    rep.ok("parse", "DXF parsed with ENTITIES and at least one entity", valid, d.error or "")
    ac = d.headers.get("$ACADVER", ""); iu = d.headers.get("$INSUNITS", "")
    iu_num = float(_num(iu, -1)) if iu else -1.0  # float: int.is_integer() exists only from Python 3.12
    iu_fact = int(iu_num) if math.isfinite(iu_num) and iu_num.is_integer() else iu
    rep.fact("acadver", ac); rep.fact("insunits", iu_fact)
    if iu and math.isfinite(iu_num) and iu_num in (1, 4):
        want = 4 if units == "mm" else 1
        rep.ok("units", "declared units match %s" % units, int(iu_num) == want,
               "INSUNITS=%s does not match %s" % (iu, units))
    else:
        if clean:
            rep.fail("units", "units are not declared", "set $INSUNITS to millimetres or inches")
        else:
            rep.warn("units", "units not declared; bounding box will be read as millimetres")
    counts = {}
    for e in d.entities: counts[e["type"]] = counts.get(e["type"], 0) + 1
    layer_counts = dict((x, sum(1 for e in d.entities if e["layer"] == x))
                        for x in sorted(set(e["layer"] for e in d.entities)))
    rep.fact("entity_counts", counts); rep.fact("layer_counts", layer_counts)
    bad = {k: v for k, v in counts.items() if (k in BAD_TYPES and k not in allowed) or (k not in KNOWN and k not in allowed)}
    warn = {k: v for k, v in counts.items() if k in WARN_TYPES and k not in allowed}
    if bad: rep.fail("entities", "CAM-risk entities present: %s" % ", ".join("%s=%d" % x for x in sorted(bad.items())))
    elif warn: rep.warn("entities", "non-cutting entities present: %s" % ", ".join("%s=%d" % x for x in sorted(warn.items())))
    else: rep.ok("entities", "all entities are accepted cutting geometry", True)
    vals, zs = _coord_values(d)
    rep.ok("planar", "all geometry is planar", all(abs(z) <= 1e-9 for z in zs), "non-zero Z/elevation found")
    finite = all(math.isfinite(x) and abs(x) <= 1e7 for x in vals)
    rep.ok("finite", "coordinates and radii are finite and bounded", finite, "NaN, infinity, or coordinate beyond 10000000 mm")
    bb = bbox(d)
    if bb:
        bb = tuple(0.0 if abs(v) < 1e-9 else v for v in bb)
    rep.fact("x_min", bb[0] if bb else None); rep.fact("y_min", bb[1] if bb else None)
    rep.fact("x_max", bb[2] if bb else None); rep.fact("y_max", bb[3] if bb else None)
    if bb:
        rep.fact("width", bb[2] - bb[0]); rep.fact("height", bb[3] - bb[1])
    if bed and bb:
        eps = 1e-6
        inside = bb[0] >= -eps and bb[1] >= -eps and bb[2] <= bed[0] + eps and bb[3] <= bed[1] + eps
        detail = "bounding box X %s..%s, Y %s..%s is outside the bed X 0..%s, Y 0..%s" % (
            num(bb[0]), num(bb[2]), num(bb[1]), num(bb[3]), num(bed[0]), num(bed[1]))
        rep.ok("envelope", "bounding box is inside the bed", inside, detail)
    else:
        rep.info("envelope", "no bed supplied; bounding box is %s" % (str(tuple(num(x) for x in bb)) if bb else "empty"))
    es = _edges(d)
    noncir = [e for e in es if e["kind"] != "circle"]
    nodes, adj = _graph(noncir, tol)
    opens = [n for n, aa in adj.items() if len(aa) == 1]; open_pts = [_node_point(n) for n in opens]
    gaps = []
    for i, p in enumerate(open_pts):
        for q in open_pts[i + 1:]: gaps.append(math.hypot(p[0] - q[0], p[1] - q[1]))
    gap = min(gaps) if gaps else None
    rep.fact("open_ends", len(opens)); rep.fact("closed_contours", len(contours(d, tol)))
    rep.fact("circles", [[e["cx"], e["cy"], e["r"]]
                           for e in es if e["kind"] == "circle"][:50])
    if opens:
        detail = "open ends: %s" % ", ".join("(%s,%s)" % (num(x), num(y)) for x, y in open_pts[:8])
        if gap is not None: detail += "; smallest open-end gap %s mm" % num(gap)
        rep.fail("closed", "open contour endpoints found", detail)
    else: rep.ok("closed", "every non-circle edge belongs to a closed loop", True)
    branches = [(n, _node_point(n), len(aa)) for n, aa in adj.items() if len(aa) > 2]
    branch_detail = ", ".join("(%s,%s) degree %d" % (num(p[0]), num(p[1]), z)
                                for _, p, z in branches[:8])
    if clean:
        rep.ok("branches", "no branch or overlap nodes found", not branches, branch_detail)
    else:
        rep.soft("branches", "branch or overlap nodes found", not branches, branch_detail)
    sigs = {}; dup = 0
    for e in es:
        if e["kind"] == "line": key = ("L",) + tuple(sorted([tuple(round(x, 4) for x in e["a"]), tuple(round(x, 4) for x in e["b"])]))
        elif e["kind"] == "circle": key = ("C", round(e["cx"], 4), round(e["cy"], 4), round(e["r"], 4))
        else:
            key = ("A", round(e["cx"], 4), round(e["cy"], 4), round(e["r"], 4),
                   round(e["start"], 4), round(e["sweep"], 4))
        dup += sigs.get(key, 0); sigs[key] = sigs.get(key, 0) + 1
    rep.ok("duplicates", "no geometrically duplicate entities", dup == 0, "%d duplicate pair(s)" % dup)
    overlaps = 0
    lines = [e for e in es if e["kind"] == "line"]
    for i, a in enumerate(lines):
        for b in lines[i + 1:]:
            ax, ay = a["a"]; bx, by = a["b"]; cx, cy = b["a"]; dx, dy = b["b"]
            if abs((bx - ax) * (dy - cy) - (by - ay) * (dx - cx)) > tol * max(1, _length(a), _length(b)): continue
            if abs((cx - ax) * (by - ay) - (cy - ay) * (bx - ax)) > tol * max(1, _length(a)): continue
            vx, vy = bx - ax, by - ay
            length = math.hypot(vx, vy) or 1
            t = lambda p: ((p[0] - ax) * vx + (p[1] - ay) * vy) / (length * length)
            ia, ib = sorted((t(a["a"]), t(a["b"]))); ic, id_ = sorted((t(b["a"]), t(b["b"])))
            overlap = max(0, min(ib, id_) - max(ia, ic)) * length
            same = (math.hypot(ax - cx, ay - cy) <= 1e-4 and
                    math.hypot(bx - dx, by - dy) <= 1e-4)
            if overlap > tol and not same:
                overlaps += 1
    overlap_detail = "%d overlapping line pair(s)" % overlaps
    if clean:
        rep.ok("overlaps", "no partial collinear overlaps", overlaps == 0, overlap_detail)
    else:
        rep.soft("overlaps", "no partial collinear overlaps", overlaps == 0, overlap_detail)
    deg = []
    for e in es:
        if (e["kind"] in ("line", "arc") and _length(e) <= 0) or (e["kind"] == "circle" and e["r"] <= 0): deg.append(e)
    for e in d.entities:
        if e["type"] in ("LWPOLYLINE", "POLYLINE") and len(e.get("vertices", [])) < 2: deg.append(e)
        if e["type"] == "ARC" and abs(e.get("end", 0) - e.get("start", 0)) <= 1e-12: deg.append(e)
    rep.ok("degenerate", "no zero length, zero radius, or zero sweep geometry", not deg, "%d degenerate item(s)" % len(deg))
    short = [e for e in es if _length(e) < min_seg]
    short_detail = "%d edge(s), shortest %s mm" % (len(short), num(min(_length(x) for x in short))) if short else ""
    if clean:
        rep.ok("tiny_segments", "all edge lengths meet the minimum", not short, short_detail)
    else:
        rep.soft("tiny_segments", "all edge lengths meet the minimum", not short, short_detail)
    pc = []
    for e in d.entities:
        is_poly = e["type"] in ("LWPOLYLINE", "POLYLINE")
        straight_poly = all(abs(v.get("bulge", 0)) <= 1e-14 for v in e.get("vertices", []))
        if is_poly and e.get("closed") and len(e.get("vertices", [])) >= 8 and straight_poly:
            fit = _circle_fit([(v["x"], v["y"]) for v in e["vertices"]])
            error = max(abs(math.hypot(v["x"] - fit[0], v["y"] - fit[1]) - fit[2])
                        for v in e["vertices"]) if fit else float("inf")
            if fit and error <= max(.02, .002 * fit[2]):
                pc.append((fit, len(e["vertices"])))
    pc_detail = "; ".join("centre (%s,%s), radius %s, %d vertices; use a true CIRCLE" %
                         (num(f[0]), num(f[1]), num(f[2]), n) for f, n in pc)
    if clean:
        rep.ok("poly_circles", "no polygon approximates a circle", not pc, pc_detail)
    else:
        rep.soft("poly_circles", "no polygon approximates a circle", not pc, pc_detail)
    straight = []
    for i, e in enumerate(es):
        if e["kind"] == "line": straight.append((e["a"], e["b"], i))
        elif e["kind"] == "arc":
            for j in range(8):
                p = e["start"] + e["sweep"] * j / 8; q = e["start"] + e["sweep"] * (j + 1) / 8
                straight.append(((e["cx"] + e["r"] * math.cos(p), e["cy"] + e["r"] * math.sin(p)),
                                 (e["cx"] + e["r"] * math.cos(q), e["cy"] + e["r"] * math.sin(q)), i))
    if len(straight) > max_intersect:
        rep.info("self_intersect", "skipped: %d straight edges exceeds max_intersect %d" %
                 (len(straight), max_intersect))
    else:
        crosses = 0
        for i, (a, b, ai) in enumerate(straight):
            for c, d2, bi in straight[i + 1:]:
                if ai == bi or set((a, b)) & set((c, d2)): continue
                if _proper(a, b, c, d2): crosses += 1
        rep.ok("self_intersect", "no non-adjacent straight edges cross", crosses == 0,
               "%d proper crossing pair(s)" % crosses)
    layers = opts.get("layers")
    if layers is not None:
        bad_layers = sorted(set(e["layer"] for e in d.entities) - set(layers))
        rep.ok("layers", "all entities use permitted layers", not bad_layers,
               "outside layers: %s" % ", ".join(bad_layers))
    else:
        lc = dict((x, sum(1 for e in d.entities if e["layer"] == x))
                  for x in sorted(set(e["layer"] for e in d.entities)))
        if len(lc) == 1 and "0" in lc and len(contours(d, tol)) > 1:
            if clean:
                rep.fail("layers", "everything is on layer 0 despite multiple closed contours", str(lc))
            else:
                rep.warn("layers", "everything is on layer 0 despite multiple closed contours", str(lc))
        else: rep.info("layers", "entity count per layer: %s" % lc)
    measured = measure(d, tol)
    length_total = sum(value["length"] for value in measured["per_layer"].values())
    rep.fact("total_length_mm", length_total)
    rep.fact("length_total", length_total)
    rep.fact("per_layer", measured["per_layer"])
    rep.fact("vertex_count", sum(len(e.get("vertices", [])) for e in d.entities))
    return rep
