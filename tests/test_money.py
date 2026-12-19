import unittest
from decimal import Decimal

from splitpot.errors import ValidationError
from splitpot.money import allocate, format_amount, get_currency, parse_amount, to_plain


class ParseAmountTests(unittest.TestCase):
    def test_accepts_strings_numbers_and_decimals(self):
        self.assertEqual(parse_amount("12.50"), 1250)
        self.assertEqual(parse_amount("12"), 1200)
        self.assertEqual(parse_amount(12), 1200)
        self.assertEqual(parse_amount(12.5), 1250)
        self.assertEqual(parse_amount(Decimal("0.01")), 1)
        self.assertEqual(parse_amount(" 7.10 "), 710)

    def test_float_that_looks_exact_is_exact(self):
        # 0.1 + 0.2 style surprises must not leak into stored amounts.
        self.assertEqual(parse_amount(19.99), 1999)
        self.assertEqual(parse_amount(0.07), 7)

    def test_currency_without_minor_unit(self):
        self.assertEqual(parse_amount("1500", "JPY"), 1500)
        with self.assertRaises(ValidationError):
            parse_amount("10.5", "JPY")

    def test_rejects_too_many_decimal_places(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_amount("12.345")
        self.assertIn("decimal places", ctx.exception.message)

    def test_trailing_zeros_are_not_extra_precision(self):
        self.assertEqual(parse_amount("12.500"), 1250)

    def test_rejects_bad_values(self):
        for bad in ("abc", "", None, True, "NaN", "Infinity", "-1", -0.01, "1e13"):
            with self.subTest(value=bad):
                with self.assertRaises(ValidationError):
                    parse_amount(bad)

    def test_zero_needs_permission(self):
        with self.assertRaises(ValidationError):
            parse_amount("0")
        self.assertEqual(parse_amount("0", allow_zero=True), 0)

    def test_error_names_the_field(self):
        with self.assertRaises(ValidationError) as ctx:
            parse_amount("x", field="price")
        self.assertEqual(ctx.exception.field, "price")


class FormattingTests(unittest.TestCase):
    def test_to_plain(self):
        self.assertEqual(to_plain(1250), "12.50")
        self.assertEqual(to_plain(5), "0.05")
        self.assertEqual(to_plain(-5), "-0.05")
        self.assertEqual(to_plain(0), "0.00")
        self.assertEqual(to_plain(1500, "JPY"), "1500")

    def test_format_amount(self):
        self.assertEqual(format_amount(123450), "$1,234.50")
        self.assertEqual(format_amount(-500), "-$5.00")
        self.assertEqual(format_amount(1200, "EUR"), "€12.00")
        self.assertEqual(format_amount(1500000, "JPY"), "¥1,500,000")
        self.assertEqual(format_amount(99, "INR"), "₹0.99")

    def test_currency_lookup(self):
        self.assertEqual(get_currency("usd").code, "USD")
        self.assertEqual(get_currency("JPY").decimals, 0)
        with self.assertRaises(ValidationError):
            get_currency("XYZ")
        with self.assertRaises(ValidationError):
            get_currency(None)


class AllocateTests(unittest.TestCase):
    def test_even_split(self):
        self.assertEqual(allocate(900, [1, 1, 1]), [300, 300, 300])

    def test_leftover_goes_to_earliest_parts(self):
        self.assertEqual(allocate(10000, [1, 1, 1]), [3334, 3333, 3333])
        self.assertEqual(allocate(5, [1, 1]), [3, 2])

    def test_proportional(self):
        self.assertEqual(allocate(100, [50, 25, 25]), [50, 25, 25])
        self.assertEqual(allocate(1000, [Decimal("33.33"), Decimal("33.33"),
                                          Decimal("33.34")]), [333, 333, 334])

    def test_leftover_goes_to_largest_remainder(self):
        # exact parts: 1.5, 2.5, 6.0 -> floors 1, 2, 6 -> one unit left over.
        self.assertEqual(allocate(10, [15, 25, 60]), [2, 2, 6])

    def test_parts_always_add_up(self):
        for total in (1, 7, 99, 100, 101, 12345, 99999):
            for weights in ([1, 1, 1], [3, 1], [1, 2, 3, 4, 5, 6, 7], [7]):
                with self.subTest(total=total, weights=weights):
                    self.assertEqual(sum(allocate(total, weights)), total)

    def test_zero_total(self):
        self.assertEqual(allocate(0, [1, 2]), [0, 0])

    def test_invalid_weights(self):
        for weights in ([], [0, 0], [1, -1]):
            with self.subTest(weights=weights):
                with self.assertRaises(ValueError):
                    allocate(100, weights)


if __name__ == "__main__":
    unittest.main()
