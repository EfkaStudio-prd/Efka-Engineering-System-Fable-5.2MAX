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


G = load("gcode")


class GcodeTests(unittest.TestCase):
    def run_code(self, text, **opts):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "job.nc")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        return G.check_gcode(p, opts)

    def status(self, report, cid):
        return next(row["status"] for row in report.rows if row["id"] == "gcode." + cid)

    def test_clean_pocket_profile_arcs(self):
        text = ("%\nG21 G90 G17 G94\nG54\nT1 M6\nS18000 M3\nG0 Z5\nG0 X100 Y100\n"
                "F800\nG1 Z-2\nG1 X200\nG1 Y200\nG1 X100\nG1 Y100\nG0 Z5\nG0 X300 Y300\n"
                "G1 Z-4 F500\nG1 X400\nG1 Y400\nG1 X300\nG1 Y300\nG0 Z5\nG0 X500 Y500\n"
                "G1 Z-2 F700\nG1 X520 Y500\nG2 X530 Y510 I0 J10\nG1 X500 Y500\nG0 Z5\nM5\nM30\n%\n")
        report = self.run_code(text, bed=(1300, 2500), max_depth=6.5)
        self.assertEqual(report.count("FAIL"), 0)
        self.assertEqual(report.facts["moves"], 21)
        self.assertEqual(self.status(report, "arcs"), "PASS")

    def test_parse_invalid_text(self):
        r = self.run_code("G21\nG90\nG1 X1 @bad\n")
        self.assertEqual(self.status(r, "parse"), "FAIL")

    def test_parse_empty(self):
        r = self.run_code("")
        self.assertEqual(self.status(r, "parse"), "FAIL")
        self.assertEqual(len(r.rows), 20)

    def test_units_wrong_and_late(self):
        r = self.run_code("G1 X1 F100\nG20\nM30\n")
        self.assertEqual(self.status(r, "units"), "FAIL")

    def test_absolute_warning(self):
        r = self.run_code("G21\nG1 X1 F100\nM30\n")
        self.assertEqual(self.status(r, "absolute"), "WARN")

    def test_relative_cut_warning(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG91 G1 X1 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "relative"), "WARN")

    def test_plane_failure(self):
        r = self.run_code("G21 G90 G18\nM3 S1000\nG0 Z5\nG1 X1 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "plane"), "FAIL")

    def test_feed_unset_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 X1\nM5 M30\n")
        self.assertEqual(self.status(r, "feed_set"), "FAIL")

    def test_feed_max_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 X1 F1000\nM5 M30\n", max_feed=500)
        self.assertEqual(self.status(r, "feed_max"), "FAIL")

    def test_plunge_over_limit_fails(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 Z-1 F1000\nM5 M30\n", max_plunge=200)
        self.assertEqual(self.status(r, "plunge"), "FAIL")

    def test_plunge_within_limit_passes(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 Z-1 F150\nM5 M30\n", max_plunge=200)
        self.assertEqual(self.status(r, "plunge"), "PASS")

    def test_bbox_ignores_assumed_origin(self):
        r = self.run_code("G21 G90 G17\nM3 S12000\nG0 Z5\nG0 X100 Y80\nG1 Z-1 F200\nG1 X140 Y80 F900\n"
                          "G1 X140 Y120\nG0 Z5\nM5\nM30\n")
        self.assertEqual((r.facts["x_min"], r.facts["x_max"], r.facts["y_min"], r.facts["y_max"]), (100.0, 140.0, 80.0, 120.0))

    def test_spindle_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nG1 Z-1 F100\nM30\n")
        self.assertEqual(self.status(r, "spindle"), "FAIL")

    def test_z_known_warning(self):
        r = self.run_code("G21 G90 G1 X1 Y1 F100\nM3 S1000\nM5 M30\n")
        self.assertEqual(self.status(r, "z_known"), "WARN")

    def test_rapid_safe_failure(self):
        r = self.run_code("G21 G90\nG0 Z2\nG0 X1 Y1\nM30\n", safe_z=5)
        self.assertEqual(self.status(r, "rapid_safe"), "FAIL")

    def test_depth_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 Z-3 F100\nM5 M30\n", max_depth=2)
        self.assertEqual(self.status(r, "depth"), "FAIL")

    def test_envelope_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 X11 F100\nM5 M30\n", bed=(10, 10))
        self.assertEqual(self.status(r, "envelope"), "FAIL")

    def test_arc_missing_center_failure(self):
        r = self.run_code("G21 G90 G17 G0 Z5\nM3 S1000\nG2 X10 Y0 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "arcs"), "FAIL")

    def test_arc_radius_failure(self):
        r = self.run_code("G21 G90 G17 G0 Z5\nM3 S1000\nG2 X10 Y0 R2 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "arcs"), "FAIL")

    def test_end_failure(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 X1 F100\nM5\n")
        self.assertEqual(self.status(r, "end"), "FAIL")

    def test_spindle_off_warning(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 X1 F100\nM30\n")
        self.assertEqual(self.status(r, "spindle_off"), "WARN")

    def test_retract_warning(self):
        r = self.run_code("G21 G90 G0 Z5\nM3 S1000\nG1 Z-1 F100\nM5\nM30\n")
        self.assertEqual(self.status(r, "retract"), "WARN")

    def test_comp_warning(self):
        r = self.run_code("G21 G90 G41 G0 Z5\nM3 S1000\nG1 X1 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "comp"), "WARN")

    def test_unsupported_warning(self):
        r = self.run_code("G21 G90 G81 G0 Z5\nM3 S1000\nG1 X1 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "unsupported"), "WARN")

    def test_comments_block_delete_and_line_numbers(self):
        r = self.run_code("(setup) /N10 G21 G90\nG0 Z5 ; safe\nM3 S1000\nG1X1F100\nM5 M30\n")
        self.assertEqual(self.status(r, "parse"), "PASS")
        self.assertEqual(r.facts["lines"], 5)

    def test_relative_positioning_and_inch_conversion(self):
        r = self.run_code("G20 G90 G0 Z.2\nM3 S1000\nG91 G1 X1 F10\nM5 M30\n", units="inch")
        self.assertEqual(self.status(r, "units"), "PASS")
        self.assertAlmostEqual(r.facts["x_max"], 25.4, places=5)

    def test_arc_extreme_is_in_envelope(self):
        r = self.run_code("G21 G90 G17 G0 Z5\nM3 S1000\nG2 X10 Y0 I5 J0 F100\nM5 M30\n", bed=(5, 10))
        self.assertEqual(self.status(r, "envelope"), "FAIL")

    def test_tools_and_facts(self):
        r = self.run_code("G21 G90 G0 Z5\nT2 M6\nM3 S12000\nG1 X1 F100\nM5 M30\n")
        self.assertEqual(self.status(r, "tools"), "INFO")
        self.assertEqual(r.facts["spindle_speeds"], [12000.0])


if __name__ == "__main__":
    unittest.main()
