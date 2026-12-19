import unittest

from splitpot.seed import seed

from tests.helpers import make_app


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.sp = make_app()
        self.addCleanup(self.sp.close)

    def test_creates_demo_groups(self):
        created = seed(self.sp)
        self.assertEqual(list(created), ["Flat 4B", "Goa Trip 2026", "Ski weekend"])
        counts = {name: self.sp.expense_repo.count(gid) for name, gid in created.items()}
        self.assertEqual(counts, {"Flat 4B": 26, "Goa Trip 2026": 7, "Ski weekend": 1})

    def test_ski_weekend_is_settled(self):
        created = seed(self.sp)
        rows = self.sp.groups.balances(created["Ski weekend"])
        self.assertTrue(all(r.net == 0 for r in rows))

    def test_refuses_to_overwrite_without_reset(self):
        seed(self.sp)
        with self.assertRaises(RuntimeError):
            seed(self.sp)
        created = seed(self.sp, reset=True)
        self.assertEqual(len(self.sp.group_repo.list()), 3)
        self.assertEqual(len(created), 3)


if __name__ == "__main__":
    unittest.main()
