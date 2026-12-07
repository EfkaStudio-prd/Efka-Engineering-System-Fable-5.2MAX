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
