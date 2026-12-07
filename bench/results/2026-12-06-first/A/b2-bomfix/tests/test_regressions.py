import unittest
from decimal import Decimal

from bomkit import BomCycleError, BomLine, Part, line_cost, money_round, parse_number, roll_up, to_mm


class RegressionTests(unittest.TestCase):
    def test_shared_depth_three_paths_are_counted(self):
        lines = [
            BomLine("A", "B", 2), BomLine("A", "C", 3),
            BomLine("B", "D", 4), BomLine("C", "D", 5),
            BomLine("D", "E", 7),
        ]
        self.assertEqual(roll_up("A", lines), {"E": Decimal("161")})

    def test_european_number_and_unit_conversion(self):
        self.assertEqual(parse_number("1,5"), Decimal("1.5"))
        self.assertEqual(parse_number("1.250,5"), Decimal("1250.5"))
        self.assertEqual(to_mm("1,5", "cm"), Decimal("15.0"))
        self.assertEqual(to_mm("1.250,5", "m"), Decimal("1250500.0"))

    def test_money_round_is_half_up(self):
        self.assertEqual(money_round(Decimal("2.675")), Decimal("2.68"))
        self.assertEqual(money_round(Decimal("2.674")), Decimal("2.67"))
        self.assertEqual(line_cost(BomLine("A", "P", "1"), {"P": Part("P", unit_cost="2.675")}), Decimal("2.68"))

    def test_cycle_error_contains_complete_cycle_path(self):
        lines = [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)]
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", lines)
        self.assertEqual(caught.exception.path, ("A", "B", "C", "A"))
        self.assertIn("A -> B -> C -> A", str(caught.exception))

    def test_rupiah_formatting(self):
        from bomkit import format_rp
        self.assertEqual(format_rp("1250000.505"), "Rp 1.250.000,51")


if __name__ == "__main__":
    unittest.main()
