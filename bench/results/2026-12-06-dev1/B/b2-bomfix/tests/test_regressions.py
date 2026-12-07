import unittest
from decimal import Decimal
from bomkit import BomCycleError, BomLine, Part, format_rp, line_cost, money_round, parse_number, roll_up, total_cost, to_mm


class RegressionTests(unittest.TestCase):
    def test_shared_deep_paths_are_all_counted(self):
        lines = [
            BomLine("A", "B", 2), BomLine("A", "C", 3),
            BomLine("B", "D", 5), BomLine("C", "B", 7),
        ]
        self.assertEqual(roll_up("A", lines), {"D": Decimal("115")})

    def test_cycle_error_contains_cycle_path(self):
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)])
        self.assertEqual(caught.exception.path, ("A", "B", "C", "A"))
        self.assertIn("A -> B -> C -> A", str(caught.exception))

    def test_locale_numbers_and_units(self):
        self.assertEqual(parse_number("1,5"), Decimal("1.5"))
        self.assertEqual(parse_number("1.250,5"), Decimal("1250.5"))
        self.assertEqual(parse_number("12.5"), Decimal("12.5"))
        self.assertEqual(to_mm("1,5", "cm"), Decimal("15.0"))
        self.assertEqual(to_mm("2", "m"), Decimal("2000"))

    def test_half_up_line_total_and_rupiah(self):
        self.assertEqual(money_round(Decimal("2.675")), Decimal("2.68"))
        parts = {"X": Part("X", unit_cost=Decimal("2.675"))}
        line = BomLine("A", "X", Decimal("1"))
        self.assertEqual(line_cost(line, parts), Decimal("2.68"))
        self.assertEqual(total_cost("A", [line], parts), Decimal("2.68"))
        self.assertEqual(format_rp(Decimal("1250000.505")), "Rp 1.250.000,51")


if __name__ == "__main__":
    unittest.main()
