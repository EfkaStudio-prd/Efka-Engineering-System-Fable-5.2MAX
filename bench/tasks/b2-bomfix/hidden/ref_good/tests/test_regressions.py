import csv
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from bomkit import BomCycleError, BomLine, Part, load_bom, money_round, roll_up, total_cost

class RegressionTests(unittest.TestCase):
    def test_shared_multilevel_quantity(self):
        lines = [BomLine("A", "B", 2), BomLine("A", "C", 3), BomLine("C", "B", 4), BomLine("B", "D", 5)]
        self.assertEqual(roll_up("A", lines)["D"], Decimal("70"))

    def test_locale_numbers_and_units(self):
        self.assertEqual(Decimal("1.5"), __import__("bomkit").parse_number("1,5"))
        self.assertEqual(Decimal("1250.5"), __import__("bomkit").parse_number("1.250,5"))
        self.assertEqual(__import__("bomkit").to_mm("1,5", "m"), Decimal("1500"))

    def test_loader_csv(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f:
            f.write("parent,child,quantity,unit\nA,B,1,cm\n")
            name = f.name
        self.assertEqual(load_bom(name)[0].quantity, Decimal("10"))
        Path(name).unlink()

    def test_half_up_edges(self):
        self.assertEqual(money_round("2.675"), Decimal("2.68"))
        self.assertEqual(money_round("2.674"), Decimal("2.67"))
        self.assertEqual(money_round("2.685"), Decimal("2.69"))

    def test_cycle_path(self):
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", [BomLine("A", "B", 1), BomLine("B", "C", 1), BomLine("C", "A", 1)])
        self.assertIn("A -> B -> C -> A", str(caught.exception))

    def test_documented_total(self):
        lines = [BomLine("A", "B", 2), BomLine("A", "C", 1)]
        parts = {"B": Part("B", unit_cost="2.675"), "C": Part("C", unit_cost="1.00")}
        self.assertEqual(total_cost("A", lines, parts), Decimal("6.35"))

if __name__ == "__main__": unittest.main()
