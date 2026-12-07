"""Measured geometry facts for the minimal DXF checker."""
import importlib.util
import math
import os


def _arc(a, b, bulge):
    chord = math.hypot(b[0] - a[0], b[1] - a[1])
    if not chord or not bulge:
        return {"kind": "line", "a": a, "b": b}
    h = chord * (1 - bulge * bulge) / (4 * bulge)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    nx, ny = -(b[1] - a[1]) / chord, (b[0] - a[0]) / chord
    cx, cy = mx + nx * h, my + ny * h
    return {"kind": "arc", "a": a, "b": b, "r": math.hypot(cx - a[0], cy - a[1]),
            "cx": cx, "cy": cy, "sweep": 4 * math.atan(bulge)}


def _edges(drawing):
    edges = []
    for ent in drawing.entities:
        typ = ent["type"]
        if typ == "LINE":
            edges.append({"kind": "line", "a": (ent["x1"], ent["y1"]), "b": (ent["x2"], ent["y2"]), "layer": ent.get("layer", "0")})
        elif typ == "CIRCLE":
            edges.append({"kind": "circle", "cx": ent["cx"], "cy": ent["cy"], "r": ent["r"], "layer": ent.get("layer", "0")})
        elif typ == "ARC":
            sweep = (ent["end"] - ent["start"]) % 360
            if abs(sweep) <= 1e-12: sweep = 0
            a = math.radians(ent["start"]); b = math.radians(ent["end"])
            edges.append({"kind": "arc", "a": (ent["cx"] + ent["r"] * math.cos(a), ent["cy"] + ent["r"] * math.sin(a)),
                          "b": (ent["cx"] + ent["r"] * math.cos(b), ent["cy"] + ent["r"] * math.sin(b)),
                          "r": ent["r"], "cx": ent["cx"], "cy": ent["cy"], "sweep": math.radians(sweep),
                          "layer": ent.get("layer", "0")})
        elif typ in ("LWPOLYLINE", "POLYLINE") and not ent.get("mesh"):
            vs = ent.get("vertices", []); limit = len(vs) if ent.get("closed") else max(0, len(vs) - 1)
            for i in range(limit):
                a = (vs[i]["x"], vs[i]["y"]); b = (vs[(i + 1) % len(vs)]["x"], vs[(i + 1) % len(vs)]["y"])
                edge = _arc(a, b, vs[i].get("bulge", 0)); edge["layer"] = ent.get("layer", "0"); edges.append(edge)
    return edges


def _length(edge):
    if edge["kind"] == "line": return math.hypot(edge["b"][0] - edge["a"][0], edge["b"][1] - edge["a"][1])
    if edge["kind"] == "circle": return 2 * math.pi * abs(edge["r"])
    return abs(edge["r"] * edge["sweep"])


def _node(p, points, tol):
    for i, q in enumerate(points):
        if math.hypot(p[0] - q[0], p[1] - q[1]) <= tol: return i
    points.append(p); return len(points) - 1


def measure(drawing, tol=0.01):
    edges = _edges(drawing); entities = {}; layers = {}
    for ent in drawing.entities:
        typ = ent["type"]; layer = ent.get("layer", "0"); entities[typ] = entities.get(typ, 0) + 1
        layers.setdefault(layer, {"entities": 0, "length": 0.0})["entities"] += 1
    for edge in edges:
        layers.setdefault(edge["layer"], {"entities": 0, "length": 0.0})["length"] += _length(edge)
    points = []; degrees = {}
    for edge in edges:
        if edge["kind"] == "circle": continue
        a = _node(edge["a"], points, tol); b = _node(edge["b"], points, tol)
        degrees[a] = degrees.get(a, 0) + 1; degrees[b] = degrees.get(b, 0) + 1
    components = 0
    components += sum(1 for edge in edges if edge["kind"] == "circle")
    adjacency = {}
    for edge in edges:
        if edge["kind"] == "circle": continue
        a = _node(edge["a"], points, tol); b = _node(edge["b"], points, tol)
        adjacency.setdefault(a, set()).add(b); adjacency.setdefault(b, set()).add(a)
    seen = set()
    for start in sorted(adjacency):
        if start in seen: continue
        stack = [start]; seen.add(start); closed = True
        while stack:
            node = stack.pop()
            if degrees.get(node, 0) != 2: closed = False
            for nxt in adjacency.get(node, ()):
                if nxt not in seen: seen.add(nxt); stack.append(nxt)
        if closed: components += 1
    return {"entities": entities, "per_layer": layers, "closed": components,
            "open_ends": sum(1 for degree in degrees.values() if degree == 1),
            "bbox": _bbox(drawing)}


def _bbox(drawing):
    # Use the checker bbox without importing its module under a package name.
    here = os.path.join(os.path.dirname(__file__), "dxf.py")
    spec = importlib.util.spec_from_file_location("_ees_dxf_bbox", here)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod.bbox(drawing)
