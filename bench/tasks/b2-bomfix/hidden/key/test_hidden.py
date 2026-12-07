import unittest
from decimal import Decimal
from bomkit import BomCycleError, BomLine, Part, money_round, parse_number, roll_up, to_mm, total_cost, format_rp

class HiddenBomTests(unittest.TestCase):
    def test_three_depth_shared(self):
        lines = [BomLine("A", "B", 2), BomLine("A", "C", 3), BomLine("C", "B", 4), BomLine("B", "D", 5)]
        self.assertEqual(roll_up("A", lines), {"D": Decimal("70")})

    def test_locale_neighbours(self):
        self.assertEqual(parse_number("1,5"), Decimal("1.5"))
        self.assertEqual(parse_number("1.250,5"), Decimal("1250.5"))
        self.assertEqual(parse_number("1.250.000"), Decimal("1250000"))

    def test_units(self):
        self.assertEqual(to_mm("2", "cm"), Decimal("20"))
        self.assertEqual(to_mm("1,5", "m"), Decimal("1500"))

    def test_edges(self):
        self.assertEqual(money_round("2.675"), Decimal("2.68"))
        self.assertEqual(money_round("2.674"), Decimal("2.67"))
        self.assertEqual(money_round("2.685"), Decimal("2.69"))

    def test_cycle(self):
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)])
        self.assertEqual(caught.exception.path, ("A", "B", "C", "A"))
        self.assertIn("A -> B -> C -> A", str(caught.exception))

    def test_total_and_format(self):
        lines = [BomLine("A", "B", 2), BomLine("A", "C", 1)]
        parts = {"B": Part("B", unit_cost="2.675"), "C": Part("C", unit_cost="1.00")}
        self.assertEqual(total_cost("A", lines, parts), Decimal("6.35"))
        self.assertEqual(format_rp("1250000.50"), "Rp 1.250.000,50")

if __name__ == "__main__": unittest.main()
