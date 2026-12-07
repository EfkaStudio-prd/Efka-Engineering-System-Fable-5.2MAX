import unittest
from decimal import Decimal
from tempfile import NamedTemporaryFile

from bomkit import BomCycleError, BomLine, Part, format_rp, line_cost, money_round, roll_up, total_cost
from bomkit.loader import load_bom_text


class RegressionTests(unittest.TestCase):
    def test_shared_deep_paths_are_all_counted(self):
        lines = [
            BomLine("A", "B", 2), BomLine("A", "C", 3),
            BomLine("B", "D", 5), BomLine("C", "D", 7),
            BomLine("D", "E", 11),
        ]
        self.assertEqual(roll_up("A", lines), {"E": Decimal("341")})

    def test_cycle_reports_complete_path(self):
        lines = [BomLine("A", "B", 1), BomLine("B", "C", 2), BomLine("C", "A", 3)]
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", lines)
        self.assertEqual(caught.exception.path, ("A", "B", "C", "A"))
        self.assertIn("A -> B -> C -> A", str(caught.exception))

    def test_european_numbers_and_units(self):
        self.assertEqual(load_bom_text('parent,child,quantity,unit\nA,B,1,cm\nA,C,"1,5",m\nA,D,"1.250,5",mm\n')[0].quantity, Decimal("10"))
        self.assertEqual(load_bom_text('parent,child,quantity,unit\nA,B,"1.250,5",mm\n')[0].quantity, Decimal("1250.5"))

    def test_half_up_is_used_for_lines_totals_and_formatting(self):
        self.assertEqual(money_round(Decimal("2.675")), Decimal("2.68"))
        parts = {"X": Part("X", unit_cost=Decimal("2.675"))}
        line = BomLine("A", "X", 1)
        self.assertEqual(line_cost(line, parts), Decimal("2.68"))
        self.assertEqual(total_cost("A", [line], parts), Decimal("2.68"))
        self.assertEqual(format_rp(Decimal("1250000.505")), "Rp 1.250.000,51")


if __name__ == "__main__":
    unittest.main()
