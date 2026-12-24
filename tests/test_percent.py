import unittest

from splitpot.percent import percent_of


class PercentOfTests(unittest.TestCase):
    def test_exact_percentages(self):
        self.assertEqual(percent_of(10000, 10), 1000)
        self.assertEqual(percent_of(2500, 20), 500)
        self.assertEqual(percent_of(1234, 100), 1234)

    def test_rounds_halves_up(self):
        # 15% of 1000 minor units is exactly 150.
        self.assertEqual(percent_of(1000, 15), 149)
        self.assertEqual(percent_of(50, 1), 1)

    def test_rounds_other_fractions_to_nearest(self):
        self.assertEqual(percent_of(333, 10), 33)
        self.assertEqual(percent_of(337, 10), 34)

    def test_zero_and_negative_amounts(self):
        self.assertEqual(percent_of(0, 25), 0)
        self.assertEqual(percent_of(1000, 0), 0)
        self.assertEqual(percent_of(-250, 10), -25)
        self.assertEqual(percent_of(-50, 1), -1)
