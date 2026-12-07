import unittest
from decimal import Decimal
from bomkit import BomLine, Part, format_rp, money_round, roll_up

class BasicTests(unittest.TestCase):
    def test_one_level(self):
        lines = [BomLine("A", "B", 2)]
        self.assertEqual(roll_up("A", lines), {"B": Decimal("2")})

    def test_unitless_model(self):
        self.assertEqual(BomLine("A", "B", "3").quantity, Decimal("3"))

    def test_format(self):
        self.assertEqual(format_rp(Decimal("1250")), "Rp 1.250,00")

    def test_simple_round(self):
        self.assertEqual(money_round(Decimal("3.14")), Decimal("3.14"))

    def test_part(self):
        self.assertEqual(Part("X", unit_cost="2.00").unit_cost, Decimal("2.00"))

if __name__ == "__main__": unittest.main()

class RegressionTests(unittest.TestCase):
    def test_shared_depth_three_paths_are_all_counted(self):
        lines = [
            BomLine("A", "B", 2), BomLine("A", "C", 3),
            BomLine("B", "D", 5), BomLine("C", "B", 7),
            BomLine("B", "E", 11), BomLine("D", "F", 13),
        ]
        self.assertEqual(roll_up("A", lines), {
            "F": Decimal("1495"), "E": Decimal("253")
        })

    def test_locale_numbers_and_metric_units(self):
        from bomkit import parse_number, to_mm
        from bomkit.loader import load_bom_text
        self.assertEqual(parse_number("1,5"), Decimal("1.5"))
        self.assertEqual(parse_number("1.250,5"), Decimal("1250.5"))
        self.assertEqual(to_mm("1,5", "m"), Decimal("1500.0"))
        self.assertEqual(load_bom_text("parent,child,quantity,unit\nA,B,2,cm\n")[0].quantity, Decimal("20"))

    def test_half_up_currency_and_rupiah_format(self):
        from bomkit import format_rp
        self.assertEqual(money_round(Decimal("2.675")), Decimal("2.68"))
        self.assertEqual(money_round(Decimal("2.674")), Decimal("2.67"))
        self.assertEqual(format_rp(Decimal("1250000.5")), "Rp 1.250.000,50")

    def test_cycle_error_contains_complete_cycle_path(self):
        from bomkit import BomCycleError
        lines = [BomLine("A", "B", 1), BomLine("B", "C", 2), BomLine("C", "A", 3)]
        with self.assertRaises(BomCycleError) as caught:
            roll_up("A", lines)
        self.assertEqual(caught.exception.path, ("A", "B", "C", "A"))
        self.assertIn("A -> B -> C -> A", str(caught.exception))
