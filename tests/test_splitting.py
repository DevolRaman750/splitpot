import unittest
from decimal import Decimal

from splitpot.errors import ValidationError
from splitpot.models import Share
from splitpot.splitting import (
    build_shares,
    split_equal,
    split_exact,
    split_percent,
    split_shares,
)


def amounts(shares):
    return {s.member_id: s.amount for s in shares}


class SplitEqualTests(unittest.TestCase):
    def test_splits_evenly(self):
        self.assertEqual(amounts(split_equal(9000, [1, 2, 3])), {1: 3000, 2: 3000, 3: 3000})
        self.assertEqual(amounts(split_equal(1000, [1, 2, 3, 4])),
                         {1: 250, 2: 250, 3: 250, 4: 250})

    def test_single_member_pays_everything(self):
        self.assertEqual(split_equal(4599, [7]), [Share(7, 4599)])

    def test_duplicate_members_are_counted_once(self):
        self.assertEqual(amounts(split_equal(600, [1, 1, 2])), {1: 300, 2: 300})

    def test_needs_members(self):
        with self.assertRaises(ValidationError):
            split_equal(100, [])


class SplitExactTests(unittest.TestCase):
    def test_exact_amounts(self):
        self.assertEqual(amounts(split_exact(1000, {1: 700, 2: 300})), {1: 700, 2: 300})

    def test_zero_share_allowed(self):
        self.assertEqual(amounts(split_exact(1000, {1: 1000, 2: 0})), {1: 1000, 2: 0})

    def test_must_add_up(self):
        with self.assertRaises(ValidationError) as ctx:
            split_exact(1000, {1: 700, 2: 200})
        self.assertIn("add up to 900", ctx.exception.message)

    def test_needs_amounts(self):
        with self.assertRaises(ValidationError):
            split_exact(1000, {})


class SplitPercentTests(unittest.TestCase):
    def test_percentages(self):
        result = split_percent(10000, {1: Decimal(50), 2: Decimal(30), 3: Decimal(20)})
        self.assertEqual(amounts(result), {1: 5000, 2: 3000, 3: 2000})

    def test_fractional_percentages_still_add_up(self):
        result = split_percent(1000, {1: Decimal("33.33"), 2: Decimal("33.33"),
                                      3: Decimal("33.34")})
        self.assertEqual(sum(s.amount for s in result), 1000)

    def test_must_total_100(self):
        with self.assertRaises(ValidationError):
            split_percent(1000, {1: Decimal(50), 2: Decimal(40)})

    def test_rejects_out_of_range(self):
        with self.assertRaises(ValidationError):
            split_percent(1000, {1: Decimal(120), 2: Decimal(-20)})


class SplitSharesTests(unittest.TestCase):
    def test_weights(self):
        self.assertEqual(amounts(split_shares(900, {1: 2, 2: 1})), {1: 600, 2: 300})

    def test_zero_weight_member_pays_nothing(self):
        self.assertEqual(amounts(split_shares(500, {1: 1, 2: 0})), {1: 500, 2: 0})

    def test_invalid(self):
        with self.assertRaises(ValidationError):
            split_shares(900, {1: 0, 2: 0})
        with self.assertRaises(ValidationError):
            split_shares(900, {1: -1, 2: 2})


class BuildSharesTests(unittest.TestCase):
    group = [10, 11, 12]

    def test_default_is_equal_between_everyone(self):
        method, shares = build_shares(None, 900, "USD", self.group)
        self.assertEqual(method, "equal")
        self.assertEqual(amounts(shares), {10: 300, 11: 300, 12: 300})

    def test_equal_between_some_members(self):
        method, shares = build_shares({"method": "equal", "members": [10, "12"]}, 500,
                                      "USD", self.group)
        self.assertEqual(amounts(shares), {10: 250, 12: 250})

    def test_exact_parses_money(self):
        _, shares = build_shares(
            {"method": "exact", "amounts": {"10": "7.50", "11": "2.50"}}, 1000, "USD", self.group
        )
        self.assertEqual(amounts(shares), {10: 750, 11: 250})

    def test_percent(self):
        _, shares = build_shares(
            {"method": "percent", "percents": {"10": 50, "11": "50"}}, 1000, "USD", self.group
        )
        self.assertEqual(amounts(shares), {10: 500, 11: 500})

    def test_shares(self):
        _, shares = build_shares(
            {"method": "shares", "shares": {"10": 3, "11": 1}}, 1000, "USD", self.group
        )
        self.assertEqual(amounts(shares), {10: 750, 11: 250})

    def test_rejects_unknown_method(self):
        with self.assertRaises(ValidationError):
            build_shares({"method": "random"}, 100, "USD", self.group)

    def test_rejects_member_outside_group(self):
        with self.assertRaises(ValidationError) as ctx:
            build_shares({"method": "equal", "members": [10, 99]}, 100, "USD", self.group)
        self.assertIn("99", ctx.exception.message)

    def test_rejects_malformed_specs(self):
        bad_specs = [
            "equal",
            {"method": "equal", "members": "10,11"},
            {"method": "exact", "amounts": []},
            {"method": "percent", "percents": {"10": True}},
            {"method": "percent", "percents": {"10": "lots"}},
            {"method": "shares", "shares": {"10": 1.5}},
            {"method": "shares", "shares": {"abc": 1}},
        ]
        for spec in bad_specs:
            with self.subTest(spec=spec):
                with self.assertRaises(ValidationError):
                    build_shares(spec, 100, "USD", self.group)


if __name__ == "__main__":
    unittest.main()
