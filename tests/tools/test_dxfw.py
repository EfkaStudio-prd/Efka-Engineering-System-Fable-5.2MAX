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


dxfw = load("dxfw")
dxf = load("dxf")


class DxfWriter(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.path = os.path.join(self.td, "part.dxf")

    def test_header_and_save_return(self):
        text = dxfw.Dxf().save(self.path)
        self.assertIn("AC1009", text)
        self.assertTrue(text.endswith("0\nEOF\n"))
        with open(self.path) as f:
            self.assertEqual(text, f.read())

    def test_shapes_round_trip_and_measure(self):
        d = dxfw.Dxf()
        d.rect(0, 0, 10, 20)
        d.rounded_rect(20, 0, 100, 50, 5)
        d.slot(70, 75, 30, 10)
        d.hole_grid(5, 5, 10, 10, 2, 2, 2)
        d.save(self.path)
        dr = dxf.parse_dxf(self.path)
        self.assertFalse(dr.error)
        self.assertEqual(len(dr.entities), 7)
        bb = dxf.bbox(dr)
        self.assertAlmostEqual(bb[0], 0)
        self.assertAlmostEqual(bb[2], 120)
        self.assertAlmostEqual(bb[3], 80)
        rr = [e for e in dr.entities if e["type"] == "POLYLINE"][1]
        self.assertAlmostEqual(abs(rr["vertices"][1]["bulge"]), 2 ** .5 - 1, places=5)
        self.assertEqual(len([e for e in dr.entities if e["type"] == "CIRCLE"]), 4)

    def test_layer_table_and_entities(self):
        d = dxfw.Dxf().layer("CUT", 1).line(0, 0, 1, 1, "CUT")
        text = d.save(self.path)
        self.assertIn("\n2\nCUT\n", text)
        self.assertIn("\n6\nCONTINUOUS\n", text)

    def test_validation_numbers(self):
        d = dxfw.Dxf()
        with self.assertRaises(ValueError):
            d.circle(0, 0, 0)
        with self.assertRaises(ValueError):
            d.line(float("nan"), 0, 1, 1)
        with self.assertRaises(ValueError):
            d.rounded_rect(0, 0, 10, 10, 6)
        with self.assertRaises(ValueError):
            d.slot(0, 0, 4, 5)

    def test_polyline_bulges(self):
        dxfw.Dxf().polyline([(0, 0, .5), (10, 0, 0), (10, 10)], True).save(self.path)
        dr = dxf.parse_dxf(self.path)
        self.assertAlmostEqual(dr.entities[0]["vertices"][0]["bulge"], .5)

    def test_slot_dimensions(self):
        dxfw.Dxf().slot(50, 40, 30, 8, 0).save(self.path)
        bb = dxf.bbox(dxf.parse_dxf(self.path))
        self.assertAlmostEqual(bb[0], 35)
        self.assertAlmostEqual(bb[2], 65)
        self.assertAlmostEqual(bb[1], 36)
        self.assertAlmostEqual(bb[3], 44)

    def test_hole_grid_centres(self):
        dxfw.Dxf().hole_grid(10, 20, 5, 7, 3, 2, 1).save(self.path)
        dr = dxf.parse_dxf(self.path)
        centres = [(e["cx"], e["cy"]) for e in dr.entities]
        self.assertEqual(centres, [(10, 20), (15, 20), (20, 20),
                                   (10, 27), (15, 27), (20, 27)])

    def test_arc_and_circle(self):
        dxfw.Dxf().arc(1, 2, 3, 0, 90).circle(4, 5, 1).save(self.path)
        dr = dxf.parse_dxf(self.path)
        self.assertEqual([e["type"] for e in dr.entities], ["ARC", "CIRCLE"])

    def test_rect_rejects_bad_shape(self):
        with self.assertRaises(ValueError):
            dxfw.Dxf().rect(0, 0, -1, 2)
        with self.assertRaises(ValueError):
            dxfw.Dxf().polyline([(0, 0)])


if __name__ == "__main__":
    unittest.main()
