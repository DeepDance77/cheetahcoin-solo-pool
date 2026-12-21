import unittest
from chtacommon.units import COIN, DECIMALS, format_chta, parse_chta


class UnitsTest(unittest.TestCase):
    def test_constants_are_eight_decimals(self):
        self.assertEqual((COIN, DECIMALS), (100_000_000, 8))      # 1 CHTA = 100.000.000 Satoshi (Cheetahcoin Core src/amount.h)

    def test_format(self):
        self.assertEqual(format_chta(50 * COIN), "50")
        self.assertEqual(format_chta(1_000_000_000_000), "10000")    # Blocksubvention 10000 CHTA (src/main.cpp GetBlockSubsidy)
        self.assertEqual(format_chta(312_500_000), "3.125")
        self.assertEqual(format_chta(150_000_000), "1.5")
        self.assertEqual(format_chta(1), "0.00000001")
        self.assertEqual(format_chta(0), "0")
        self.assertEqual(format_chta(-225_000_000), "-2.25")

    def test_parse_roundtrip(self):
        for units in (0, 1, 99, 100, 5_000, 312_500_000, 123_456_789, 2_100_000_000_000_000):
            self.assertEqual(parse_chta(format_chta(units)), units)

    def test_parse_rejects_bad_input(self):
        for bad in ("", "abc", "1.2.3", "0.000000001", "1e6"):
            with self.assertRaises(ValueError):
                parse_chta(bad)

    def test_format_rejects_float(self):
        with self.assertRaises(TypeError):
            format_chta(1.5)


if __name__ == "__main__":
    unittest.main()
