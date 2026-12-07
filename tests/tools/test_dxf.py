import importlib.util
import os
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


dxf = load("dxf")


def entity(kind, values=""):
    return "0\n%s\n%s" % (kind, values)


def drawing(body, header=True):
    h = ("0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1027\n"
         "9\n$INSUNITS\n70\n4\n0\nENDSEC\n") if header else ""
    return h + "0\nSECTION\n2\nENTITIES\n" + body + "0\nENDSEC\n0\nEOF\n"


def run(text, opts=None, binary=False):
    td = tempfile.mkdtemp()
    path = os.path.join(td, "x.dxf")
    with open(path, "wb" if binary else "w") as f:
        f.write(text)
    return path, dxf.check_dxf(path, opts)


LINE = "10\n0\n20\n0\n11\n10\n21\n0\n"
CIRCLE = "10\n0\n20\n0\n40\n2\n"


class DxfChecks(unittest.TestCase):
    def test_clean_hand_lwpolyline_bulges(self):
        vals = ("8\nCUT\n70\n1\n10\n5\n20\n0\n10\n95\n20\n0\n42\n-0.414214\n"
                "10\n100\n20\n5\n10\n100\n20\n45\n42\n-0.414214\n"
                "10\n95\n20\n50\n10\n5\n20\n50\n42\n-0.414214\n"
                "10\n0\n20\n45\n10\n0\n20\n5\n42\n-0.414214\n")
        body = entity("LWPOLYLINE", vals) + entity("CIRCLE", "8\nCUT\n" + CIRCLE)
        _, rep = run(drawing(body))
        self.assertEqual(rep.count("FAIL"), 0)

    def test_binary_parse_fail(self):
        _, rep = run(b"AutoCAD Binary DXF\x00", binary=True)
        self.assertIn("dxf.parse", rep.ids("FAIL"))

    def test_odd_parse_fail(self):
        _, rep = run("0\nSECTION\n2\nENTITIES\n0\n")
        self.assertIn("dxf.parse", rep.ids("FAIL"))

    def test_missing_entities_fail(self):
        _, rep = run("0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n")
        self.assertIn("dxf.parse", rep.ids("FAIL"))

    def test_r12_crlf_without_header(self):
        text = "0\r\nSECTION\r\n2\r\nENTITIES\r\n" + entity("LINE", LINE).replace("\n", "\r\n")
        _, rep = run(text + "0\r\nENDSEC\r\n0\r\nEOF\r\n")
        self.assertIn("dxf.units", rep.ids("WARN"))

    def test_units_fail(self):
        _, rep = run(drawing(entity("CIRCLE", CIRCLE)).replace("70\n4", "70\n1"))
        self.assertIn("dxf.units", rep.ids("FAIL"))

    def test_entities_bad_fail(self):
        _, rep = run(drawing(entity("SPLINE")))
        self.assertIn("dxf.entities", rep.ids("FAIL"))

    def test_entities_warning(self):
        _, rep = run(drawing(entity("TEXT")))
        self.assertIn("dxf.entities", rep.ids("WARN"))

    def test_entities_allow(self):
        _, rep = run(drawing(entity("SPLINE")), {"allow": ["SPLINE"]})
        self.assertNotIn("dxf.entities", rep.ids("FAIL"))

    def test_planar_fail(self):
        zline = "10\n0\n20\n0\n30\n1\n11\n10\n21\n0\n31\n1\n"
        _, rep = run(drawing(entity("LINE", zline)))
        self.assertIn("dxf.planar", rep.ids("FAIL"))

    def test_finite_fail(self):
        _, rep = run(drawing(entity("POINT", "10\n10000001\n20\n0\n")))
        self.assertIn("dxf.finite", rep.ids("FAIL"))

    def test_envelope_fail(self):
        _, rep = run(drawing(entity("CIRCLE", "10\n20\n20\n20\n40\n2\n")),
                     {"bed": (10, 10)})
        self.assertIn("dxf.envelope", rep.ids("FAIL"))

    def test_closed_gap_fail(self):
        body = entity("LINE", LINE) + entity("LINE", "10\n10.03\n20\n0\n11\n20\n21\n0\n")
        _, rep = run(drawing(body))
        row = next(x for x in rep.rows if x["id"] == "dxf.closed")
        self.assertIn("dxf.closed", rep.ids("FAIL"))
        self.assertIn("0.030", row["detail"])

    def test_closed_snap_pass(self):
        body = entity("LINE", LINE) + entity("LINE", "10\n10.005\n20\n0\n11\n0\n21\n0\n")
        _, rep = run(drawing(body))
        self.assertNotIn("dxf.closed", rep.ids("FAIL"))

    def test_branches_warn(self):
        body = entity("LINE", LINE) + entity("LINE", "10\n10\n20\n0\n11\n20\n21\n0\n")
        body += entity("LINE", "10\n10\n20\n0\n11\n10\n21\n5\n")
        _, rep = run(drawing(body))
        self.assertIn("dxf.branches", rep.ids("WARN"))

    def test_duplicates_fail(self):
        _, rep = run(drawing(entity("LINE", LINE) * 2))
        self.assertIn("dxf.duplicates", rep.ids("FAIL"))

    def test_overlaps_warn(self):
        body = entity("LINE", LINE) + entity("LINE", "10\n5\n20\n0\n11\n15\n21\n0\n")
        _, rep = run(drawing(body))
        self.assertIn("dxf.overlaps", rep.ids("WARN"))

    def test_degenerate_fail(self):
        body = entity("LINE", "10\n0\n20\n0\n11\n0\n21\n0\n")
        body += entity("CIRCLE", "10\n0\n20\n0\n40\n0\n")
        body += entity("ARC", "10\n0\n20\n0\n40\n2\n50\n1\n51\n1\n")
        body += entity("LWPOLYLINE", "70\n1\n10\n0\n20\n0\n")
        _, rep = run(drawing(body))
        self.assertIn("dxf.degenerate", rep.ids("FAIL"))

    def test_tiny_warn(self):
        _, rep = run(drawing(entity("LINE", "10\n0\n20\n0\n11\n0.01\n21\n0\n")))
        self.assertIn("dxf.tiny_segments", rep.ids("WARN"))

    def test_poly_circle_warn(self):
        import math
        vals = "8\n0\n70\n1\n"
        for i in range(36):
            vals += "10\n%s\n20\n%s\n" % (10 * math.cos(i * 2 * math.pi / 36),
                                                10 * math.sin(i * 2 * math.pi / 36))
        _, rep = run(drawing(entity("LWPOLYLINE", vals)))
        self.assertIn("dxf.poly_circles", rep.ids("WARN"))

    def test_self_intersect_fail(self):
        body = entity("LINE", "10\n0\n20\n0\n11\n10\n21\n10\n")
        body += entity("LINE", "10\n0\n20\n10\n11\n10\n21\n0\n")
        _, rep = run(drawing(body))
        self.assertIn("dxf.self_intersect", rep.ids("FAIL"))

    def test_self_intersect_skip(self):
        body = "".join(entity("LINE", "10\n%d\n20\n0\n11\n%d\n21\n1\n" % (i, i))
                       for i in range(11))
        _, rep = run(drawing(body), {"max_intersect": 2})
        self.assertIn("dxf.self_intersect", rep.ids("INFO"))

    def test_layers_fail(self):
        _, rep = run(drawing(entity("CIRCLE", "8\nCUT\n" + CIRCLE)),
                     {"layers": ["OTHER"]})
        self.assertIn("dxf.layers", rep.ids("FAIL"))

    def test_layers_info(self):
        _, rep = run(drawing(entity("CIRCLE", CIRCLE)))
        self.assertIn("dxf.layers", rep.ids("INFO"))

    def test_facts_bbox_and_contours(self):
        body = entity("CIRCLE", "10\n4\n20\n5\n40\n2\n")
        path, rep = run(drawing(body))
        self.assertEqual(rep.facts["width"], 4.0)
        self.assertEqual(dxf.bbox(dxf.parse_dxf(path)), (2.0, 3.0, 6.0, 7.0))
        self.assertEqual(len(dxf.contours(dxf.parse_dxf(path), .01)), 1)

    def test_insert_count(self):
        body = entity("INSERT", "8\n0\n2\nBLOCKA\n10\n0\n20\n0\n")
        _, rep = run(drawing(body))
        self.assertEqual(rep.facts["entity_counts"]["INSERT"], 1)
        self.assertIn("dxf.entities", rep.ids("WARN"))

    def test_polyline_vertices(self):
        body = entity("POLYLINE", "8\n0\n70\n1\n")
        body += entity("VERTEX", "8\n0\n10\n0\n20\n0\n")
        body += entity("VERTEX", "8\n0\n10\n5\n20\n0\n") + entity("SEQEND")
        _, rep = run(drawing(body))
        self.assertEqual(rep.facts["vertex_count"], 2)


    def test_missing_units_warn_even_r12_and_clean_fails(self):
        path, normal = run(drawing(entity("CIRCLE", CIRCLE), header=False))
        self.assertIn("dxf.units", normal.ids("WARN"))
        strict = dxf.check_dxf(path, {"clean": True})
        self.assertIn("dxf.units", strict.ids("FAIL"))
        self.assertTrue(strict.facts["clean_mode"])

    def test_clean_promotes_geometry_warnings_to_fail(self):
        body = entity("LINE", "10\n0\n20\n0\n11\n0.01\n21\n0\n")
        body += entity("LINE", "10\n0.005\n20\n0\n11\n10\n21\n0\n")
        normal = run(drawing(body))[1]
        strict = run(drawing(body), {"clean": True})[1]
        self.assertIn("dxf.tiny_segments", normal.ids("WARN"))
        self.assertIn("dxf.tiny_segments", strict.ids("FAIL"))
        overlap = entity("LINE", "10\n0\n20\n0\n11\n10\n21\n0\n")
        overlap += entity("LINE", "10\n5\n20\n0\n11\n15\n21\n0\n")
        self.assertIn("dxf.overlaps", dxf.check_dxf(run(drawing(overlap))[0], {"clean": True}).ids("FAIL"))

    def test_measure_exact_per_layer_and_facts(self):
        body = entity("LINE", "8\nCUT\n10\n0\n20\n0\n11\n3\n21\n0\n")
        body += entity("CIRCLE", "8\nHOLES\n10\n10\n20\n10\n40\n2\n")
        path, rep = run(drawing(body))
        measured = dxf.measure(dxf.parse_dxf(path))
        self.assertEqual(measured["entities"], {"LINE": 1, "CIRCLE": 1})
        self.assertAlmostEqual(measured["per_layer"]["CUT"]["length"], 3.0)
        self.assertAlmostEqual(measured["per_layer"]["HOLES"]["length"], 4 * 3.141592653589793)
        total = sum(item["length"] for item in measured["per_layer"].values())
        self.assertEqual(rep.facts["length_total"], total)
        self.assertEqual(rep.facts["per_layer"], measured["per_layer"])


if __name__ == "__main__":
    unittest.main()
