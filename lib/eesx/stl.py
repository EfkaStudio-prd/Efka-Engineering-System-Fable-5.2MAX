"""Static validation checks for binary and ASCII STL meshes."""
import math
import re
import struct

from eesx.core import Report, num

_FLOAT = r"[+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[Ee][+-]?\d+)?"
_VERTEX = re.compile(r"\bvertex\s+(%s)\s+(%s)\s+(%s)\b" % (_FLOAT, _FLOAT, _FLOAT), re.I)


def _ascii_triangles(data):
    try:
        text = data.decode("ascii")
    except (UnicodeDecodeError, AttributeError):
        return None
    if not re.search(r"\bsolid\b", text[:200], re.I) or not re.search(r"\bfacet\s+normal\b", text, re.I):
        return None
    triangles = []
    for block in re.findall(r"\bfacet\b.*?\bendfacet\b", text, re.I | re.S):
        verts = _VERTEX.findall(block)
        if len(verts) != 3:
            return None
        triangles.append(tuple(tuple(float(x) for x in v) for v in verts))
    return triangles if triangles else None


def _binary_triangles(data):
    if len(data) < 84:
        return None
    try:
        count = struct.unpack_from("<I", data, 80)[0]
    except struct.error:
        return None
    if len(data) != 84 + 50 * count:
        return None
    triangles = []
    try:
        for i in range(count):
            off = 84 + i * 50
            vals = struct.unpack_from("<12f", data, off)
            triangles.append((tuple(vals[3:6]), tuple(vals[6:9]), tuple(vals[9:12])))
    except struct.error:
        return None
    return triangles


def _qpoint(p, decimals):
    return tuple(round(float(v), decimals) for v in p)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _triangle_area(t):
    c = _cross(_sub(t[1], t[0]), _sub(t[2], t[0]))
    return 0.5 * math.sqrt(_dot(c, c))


def check_stl(path, opts=None):
    """Return deterministic STL parsing, topology, winding, volume and size checks."""
    opts = dict(opts or {})
    min_size = float(opts.get("min_size", 0.1))
    max_size = float(opts.get("max_size", 2000.0))
    weld = int(opts.get("weld", 5))
    rep = Report("stl", path)
    data = None
    error = None
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        error = str(exc)
    triangles = None
    fmt = "unknown"
    if data is not None:
        # The exact binary size rule wins even when the header begins with solid.
        triangles = _binary_triangles(data)
        if triangles is not None:
            fmt = "binary"
        else:
            triangles = _ascii_triangles(data)
            if triangles is not None:
                fmt = "ascii"
    finite = True
    if triangles is not None:
        finite = all(math.isfinite(v) for tri in triangles for p in tri for v in p)
    if error or triangles is None or not triangles:
        why = "unreadable file" if error else ("truncated or unrecognized STL" if triangles is None else "zero triangles")
        rep.fail("parse", "STL parsing failed", why)
    else:
        rep.ok("parse", "STL parsed successfully", True)
    if not finite:
        rep.fail("finite", "Mesh contains NaN or infinity", "Non-finite coordinates cannot be checked safely")
    else:
        rep.ok("finite", "All vertex coordinates are finite", True)
    if triangles is None:
        triangles = []
    welded = [tuple(_qpoint(p, weld) for p in tri) for tri in triangles]
    areas = [_triangle_area(t) for t in welded]
    deg = sum(1 for a in areas if a <= 0.0)
    ratio = (float(deg) / len(welded)) if welded else 1.0
    if not welded:
        rep.fail("degenerate", "No triangles are available to assess", "")
    elif deg == 0:
        rep.ok("degenerate", "No zero-area triangles", True)
    elif ratio <= 0.01:
        rep.warn("degenerate", "Mesh contains a small number of zero-area triangles", "%d of %d triangles" % (deg, len(welded)))
    else:
        rep.fail("degenerate", "Too many zero-area triangles", "%d of %d triangles" % (deg, len(welded)))
    edge_counts = {}
    directed = {}
    for tri in welded:
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            edge_counts[tuple(sorted((a, b)))] = edge_counts.get(tuple(sorted((a, b))), 0) + 1
            directed[(a, b)] = directed.get((a, b), 0) + 1
    open_edges = sum(1 for n in edge_counts.values() if n == 1)
    over_edges = sum(1 for n in edge_counts.values() if n > 2)
    watertight = bool(welded) and not open_edges and not over_edges and all(n == 2 for n in edge_counts.values())
    if watertight:
        rep.ok("watertight", "Every undirected edge has exactly two triangles", True)
    else:
        rep.fail("watertight", "Mesh is not watertight", "%d open edges, %d over-shared edges" % (open_edges, over_edges))
    duplicate_directed = sum(1 for n in directed.values() if n > 1)
    if not watertight:
        rep.info("winding", "Winding cannot be judged because the mesh is not watertight")
    elif duplicate_directed:
        rep.fail("winding", "A directed edge is used more than once", "%d duplicated directed edges" % duplicate_directed)
    else:
        rep.ok("winding", "Directed edges have consistent use", True)
    volume = 0.0
    area = sum(areas)
    for tri in welded:
        volume += _dot(tri[0], _cross(tri[1], tri[2])) / 6.0
    if not watertight:
        rep.info("volume", "Signed volume is not reliable because the mesh is not watertight")
    elif volume > 0:
        rep.ok("volume", "Signed volume is positive", True)
    elif volume < 0:
        rep.warn("volume", "Signed volume is negative; normals point inward", "Volume: %s mm3" % num(volume))
    else:
        rep.fail("volume", "Signed volume is zero", "A watertight mesh should enclose positive or negative volume")
    points = [p for tri in welded for p in tri]
    if points:
        mins = [min(p[i] for p in points) for i in range(3)]
        maxs = [max(p[i] for p in points) for i in range(3)]
        sizes = [maxs[i] - mins[i] for i in range(3)]
    else:
        mins = [0.0, 0.0, 0.0]
        maxs = [0.0, 0.0, 0.0]
        sizes = [0.0, 0.0, 0.0]
    largest = max(sizes)
    if largest < min_size or largest > max_size:
        rep.warn("size", "Largest bounding-box side suggests wrong units",
                 "Largest side %s mm; expected %s to %s mm" %
                 (num(largest), num(min_size), num(max_size)))
    else:
        rep.ok("size", "Bounding-box size is within expected limits", True)
    rep.fact("format", fmt)
    rep.fact("triangles", len(triangles))
    rep.fact("vertices_welded", len(set(p for tri in welded for p in tri)))
    rep.fact("bbox", {"min": mins, "max": maxs})
    rep.fact("size_x", sizes[0]); rep.fact("size_y", sizes[1]); rep.fact("size_z", sizes[2])
    rep.fact("volume_mm3", volume); rep.fact("area_mm2", area)
    return rep
