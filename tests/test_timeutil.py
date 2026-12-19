import re
import unittest
from datetime import date, datetime

from splitpot.errors import ValidationError
from splitpot.timeutil import (
    month_bounds,
    normalize_spent_at,
    now_iso,
    optional_date,
    parse_date,
    parse_month,
)


class SpentAtTests(unittest.TestCase):
    def test_accepted_forms(self):
        cases = {
            "2026-03-31": "2026-03-31T00:00:00",
            "2026-03-31T19:30": "2026-03-31T19:30:00",
            "2026-03-31 19:30": "2026-03-31T19:30:00",
            "2026-03-31T19:30:05": "2026-03-31T19:30:05",
            " 2026-03-31 ": "2026-03-31T00:00:00",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(normalize_spent_at(raw), expected)

    def test_date_and_datetime_objects(self):
        self.assertEqual(normalize_spent_at(date(2026, 1, 2)), "2026-01-02T00:00:00")
        self.assertEqual(normalize_spent_at(datetime(2026, 1, 2, 3, 4, 5, 999)),
                         "2026-01-02T03:04:05")

    def test_rejected_forms(self):
        for raw in ("31/03/2026", "2026-02-30", "2026-03-31T25:00", "2026-03-31T10:00Z",
                    "yesterday", 20260331, None):
            with self.subTest(raw=raw):
                with self.assertRaises(ValidationError):
                    normalize_spent_at(raw)


class DateTests(unittest.TestCase):
    def test_parse_date(self):
        self.assertEqual(parse_date("2026-02-28"), date(2026, 2, 28))
        with self.assertRaises(ValidationError):
            parse_date("2026-02-29")
        with self.assertRaises(ValidationError):
            parse_date("2026-2-1")

    def test_optional_date(self):
        self.assertIsNone(optional_date(None, "from"))
        self.assertIsNone(optional_date("", "from"))
        self.assertEqual(optional_date("2026-01-01", "from"), date(2026, 1, 1))

    def test_parse_month(self):
        self.assertEqual(parse_month("2026-03"), (2026, 3))
        for bad in ("2026-13", "2026-3", "March", None):
            with self.subTest(value=bad):
                with self.assertRaises(ValidationError):
                    parse_month(bad)

    def test_month_bounds(self):
        self.assertEqual(month_bounds(2026, 2), (date(2026, 2, 1), date(2026, 2, 28)))
        self.assertEqual(month_bounds(2028, 2)[1], date(2028, 2, 29))
        self.assertEqual(month_bounds(2026, 12)[1], date(2026, 12, 31))

    def test_now_iso_is_utc(self):
        self.assertRegex(now_iso(), re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"))


if __name__ == "__main__":
    unittest.main()
