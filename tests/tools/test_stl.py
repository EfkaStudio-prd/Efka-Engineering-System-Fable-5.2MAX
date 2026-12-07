import importlib.util
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
for _lib in (os.path.join(HERE, "..", "..", "lib"),):
    if os.path.isdir(os.path.join(_lib, "eesx")) and _lib not in sys.path:
        sys.path.insert(0, _lib)


def load(name):
    for base in (HERE, os.path.join(HERE, "..", "..", "lib", "eesx")):
        p = os.path.join(base, name + ".py")
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location("eesx_" + name, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise ImportError(name)


S = load("stl")


class StlTests(unittest.TestCase):
    vertices = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    cube = [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4), (3, 7, 6), (3, 6, 2),
            (0, 4, 7), (0, 7, 3), (1, 2, 6), (1, 6, 5)]

    def mesh(self, indices=None, scale=1.0):
        indices = self.cube if indices is None else indices
        return [tuple(tuple(scale * x for x in self.vertices[i]) for i in tri) for tri in indices]

    def binary(self, triangles, header=b"STL test"):
        data = header.ljust(80, b" ")[:80] + struct.pack("<I", len(triangles))
        for tri in triangles:
            data += struct.pack("<12f", 0, 0, 0, *(tri[0] + tri[1] + tri[2])) + struct.pack("<H", 0)
        return data

    def ascii(self, triangles):
        out = ["solid cube"]
        for tri in triangles:
            out += [" facet normal 0 0 0", "  outer loop"]
            out += ["   vertex %s %s %s" % p for p in tri]
            out += ["  endloop", " endfacet"]
        out.append("endsolid cube")
        return ("\n".join(out) + "\n").encode("ascii")

    def run_data(self, data, **opts):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "mesh.stl")
        with open(p, "wb") as fh:
            fh.write(data)
        return S.check_stl(p, opts)

    def status(self, report, cid):
        return next(row["status"] for row in report.rows if row["id"] == "stl." + cid)

    def test_binary_cube(self):
        r = self.run_data(self.binary(self.mesh()))
        self.assertEqual(self.status(r, "parse"), "PASS")
        self.assertEqual(r.facts["format"], "binary")
        self.assertEqual(r.facts["triangles"], 12)
        self.assertEqual(self.status(r, "watertight"), "PASS")
        self.assertEqual(self.status(r, "winding"), "PASS")
        self.assertEqual(self.status(r, "volume"), "PASS")

    def test_ascii_cube(self):
        r = self.run_data(self.ascii(self.mesh()))
        self.assertEqual(self.status(r, "parse"), "PASS")
        self.assertEqual(r.facts["format"], "ascii")
        self.assertEqual(r.facts["vertices_welded"], 8)

    def test_solid_header_binary_uses_size_rule(self):
        r = self.run_data(self.binary(self.mesh(), b"solid binary-looking header"))
        self.assertEqual(r.facts["format"], "binary")

    def test_missing_face_is_not_watertight(self):
        r = self.run_data(self.binary(self.mesh(self.cube[:-2])))
        self.assertEqual(self.status(r, "watertight"), "FAIL")
        self.assertEqual(self.status(r, "winding"), "INFO")
        self.assertEqual(self.status(r, "volume"), "INFO")

    def test_flipped_triangle_fails_winding(self):
        indices = list(self.cube)
        indices[0] = (indices[0][0], indices[0][2], indices[0][1])
        r = self.run_data(self.binary(self.mesh(indices)))
        self.assertEqual(self.status(r, "watertight"), "PASS")
        self.assertEqual(self.status(r, "winding"), "FAIL")

    def test_tiny_cube_warns_size(self):
        r = self.run_data(self.binary(self.mesh(scale=0.01)))
        self.assertEqual(self.status(r, "size"), "WARN")
        self.assertAlmostEqual(r.facts["size_x"], 0.01, places=5)

    def test_truncated_binary_fails_parse(self):
        r = self.run_data(b"x" * 90)
        self.assertEqual(self.status(r, "parse"), "FAIL")
        self.assertEqual(self.status(r, "watertight"), "FAIL")

    def test_nonfinite_binary_fails_finite(self):
        tri = [((float("nan"), 0, 0), (1, 0, 0), (0, 1, 0))]
        r = self.run_data(self.binary(tri))
        self.assertEqual(self.status(r, "parse"), "PASS")
        self.assertEqual(self.status(r, "finite"), "FAIL")

    def test_degenerate_triangle_warns_at_one_percent(self):
        tris = self.mesh() * 10 + [((0, 0, 0), (0, 0, 0), (0, 0, 0))]
        r = self.run_data(self.binary(tris))
        self.assertEqual(self.status(r, "degenerate"), "WARN")

    def test_malformed_ascii_fails_parse(self):
        r = self.run_data(b"solid broken\n facet normal 0 0 0\n endfacet\nendsolid\n")
        self.assertEqual(self.status(r, "parse"), "FAIL")

    def test_unreadable_path_returns_report(self):
        r = S.check_stl(os.path.join(tempfile.mkdtemp(), "missing.stl"))
        self.assertEqual(self.status(r, "parse"), "FAIL")
        self.assertEqual(len(r.rows), 7)


if __name__ == "__main__":
    unittest.main()
