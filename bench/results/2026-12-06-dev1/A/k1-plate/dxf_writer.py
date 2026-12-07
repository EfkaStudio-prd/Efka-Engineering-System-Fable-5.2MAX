# Copied by `ees cad writer`. Standalone: Python standard library only. Check every file it writes with
# `ees check dxf <file>` and measure the result back from the saved file.
"""Tiny R12 DXF writer for millimetre CNC geometry.

Example (12 lines)::

    from dxfw import Dxf
    d = Dxf()
    d.layer("CUT", 1)
    d.rect(0, 0, 100, 50, "CUT")
    d.circle(25, 25, 5, "CUT")
    d.slot(70, 25, 30, 8, layer="CUT")
    d.hole_grid(10, 10, 20, 20, 3, 2, 2, "CUT")
    text = d.save("part.dxf")
    assert text

All coordinates and dimensions are millimetres by convention.
"""
import math


def _v(x, name="number"):
    try: x = float(x)
    except (TypeError, ValueError): raise ValueError("%s must be numeric" % name)
    if not math.isfinite(x): raise ValueError("%s must be finite" % name)
    return x


def _n(x):
    x = _v(x)
    if abs(x) < 0.0000005: x = 0.0
    return ("%.6f" % x).rstrip("0").rstrip(".") or "0"


class Dxf(object):
    def __init__(self):
        self.layers = {"0": 7}
        self.entities = []

    def layer(self, name, color=7):
        if not isinstance(name, str) or not name: raise ValueError("layer name must be non-empty")
        self.layers[name] = int(color)
        return self

    def _layer(self, layer):
        if layer not in self.layers: self.layer(layer)
        return layer

    def line(self, x1, y1, x2, y2, layer="0"):
        self.entities.append(("LINE", self._layer(layer), (_v(x1), _v(y1), _v(x2), _v(y2))))
        return self

    def circle(self, cx, cy, r, layer="0"):
        r = _v(r, "radius")
        if r <= 0: raise ValueError("radius must be positive")
        self.entities.append(("CIRCLE", self._layer(layer), (_v(cx), _v(cy), r)))
        return self

    def arc(self, cx, cy, r, start_deg, end_deg, layer="0"):
        r = _v(r, "radius")
        if r <= 0: raise ValueError("radius must be positive")
        self.entities.append(("ARC", self._layer(layer), (_v(cx), _v(cy), r, _v(start_deg), _v(end_deg))))
        return self

    def polyline(self, points, closed=True, layer="0"):
        vals = []
        for p in points:
            if len(p) not in (2, 3): raise ValueError("polyline points need x,y[,bulge]")
            vals.append((_v(p[0]), _v(p[1]), _v(p[2], "bulge") if len(p) == 3 else 0.0))
        if len(vals) < 2: raise ValueError("polyline needs at least two points")
        self.entities.append(("POLYLINE", self._layer(layer), (vals, bool(closed))))
        return self

    def rect(self, x, y, w, h, layer="0"):
        x, y, w, h = _v(x), _v(y), _v(w, "width"), _v(h, "height")
        if w <= 0 or h <= 0: raise ValueError("rectangle sides must be positive")
        return self.polyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True, layer)

    def rounded_rect(self, x, y, w, h, r, layer="0"):
        x, y, w, h, r = _v(x), _v(y), _v(w, "width"), _v(h, "height"), _v(r, "corner radius")
        if w <= 0 or h <= 0: raise ValueError("rectangle sides must be positive")
        if r <= 0 or r > min(w, h) / 2: raise ValueError("corner radius is larger than half a side")
        b = -(math.sqrt(2) - 1)  # clockwise quarter arcs
        p = [(x + r, y, 0), (x + w - r, y, b), (x + w, y + r, 0),
             (x + w, y + h - r, b), (x + w - r, y + h, 0), (x + r, y + h, b),
             (x, y + h - r, 0), (x, y + r, b)]
        return self.polyline(p, True, layer)

    def slot(self, cx, cy, length, width, angle_deg=0, layer="0"):
        cx, cy, length, width, angle_deg = _v(cx), _v(cy), _v(length, "length"), _v(width, "width"), _v(angle_deg)
        if length <= 0 or width <= 0 or length < width: raise ValueError("slot length must be at least its width")
        a, r = math.radians(angle_deg), width / 2.0; half = (length - width) / 2.0
        local = [(-half, r, 0), (half, r, -1.0), (half, -r, 0), (-half, -r, -1.0)]
        def rot(p): return (cx + p[0] * math.cos(a) - p[1] * math.sin(a), cy + p[0] * math.sin(a) + p[1] * math.cos(a), p[2])
        return self.polyline([rot(p) for p in local], True, layer)

    def hole_grid(self, x0, y0, dx, dy, nx, ny, r, layer="0"):
        if int(nx) != nx or int(ny) != ny or nx < 1 or ny < 1: raise ValueError("grid counts must be positive integers")
        for iy in range(int(ny)):
            for ix in range(int(nx)): self.circle(_v(x0) + ix * _v(dx), _v(y0) + iy * _v(dy), r, layer)
        return self

    def save(self, path):
        out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009",
               "9", "$INSUNITS", "70", "4", "9", "$MEASUREMENT", "70", "1",
               "0", "ENDSEC", "0", "SECTION", "2", "TABLES", "0", "TABLE",
               "2", "LTYPE", "70", "1", "0", "LTYPE", "2", "CONTINUOUS",
               "70", "0", "3", "Solid line", "72", "65", "73", "0", "40", "0",
               "0", "ENDTAB", "0", "TABLE", "2", "LAYER", "70", str(len(self.layers))]
        for name, color in self.layers.items(): out += ["0", "LAYER", "2", name, "70", "0", "62", str(color), "6", "CONTINUOUS"]
        out += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
        for typ, layer, data in self.entities:
            out += ["0", typ]
            if typ == "LINE":
                x1, y1, x2, y2 = data; out += ["8", layer, "10", _n(x1), "20", _n(y1), "11", _n(x2), "21", _n(y2)]
            elif typ == "CIRCLE":
                cx, cy, r = data; out += ["8", layer, "10", _n(cx), "20", _n(cy), "40", _n(r)]
            elif typ == "ARC":
                cx, cy, r, s, e = data; out += ["8", layer, "10", _n(cx), "20", _n(cy), "40", _n(r), "50", _n(s), "51", _n(e)]
            else:
                vals, closed = data; out += ["8", layer, "66", "1", "70", "1" if closed else "0"]
                for x, y, b in vals: out += ["0", "VERTEX", "8", layer, "10", _n(x), "20", _n(y)] + (["42", _n(b)] if b else [])
                out += ["0", "SEQEND"]
        out += ["0", "ENDSEC", "0", "EOF"]
        text = "\n".join(out) + "\n"
        with open(path, "w", newline="\n") as f: f.write(text)
        return text
