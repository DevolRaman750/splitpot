import unittest
from datetime import date

from splitpot.db import SCHEMA_VERSION, Database
from splitpot.errors import Conflict, NotFound
from splitpot.repositories import ExpenseFilter

from tests.helpers import SplitpotTestCase


class MigrationTests(unittest.TestCase):
    def test_fresh_database_is_fully_migrated(self):
        db = Database(":memory:")
        self.addCleanup(db.close)
        self.assertEqual(db.migrate(), [1, 2, 3])
        self.assertEqual(db.current_version(), SCHEMA_VERSION)

    def test_migrate_is_idempotent(self):
        db = Database(":memory:")
        self.addCleanup(db.close)
        db.migrate()
        self.assertEqual(db.migrate(), [])

    def test_nested_transaction_rolls_back_as_a_whole(self):
        db = Database(":memory:")
        self.addCleanup(db.close)
        db.migrate()
        with self.assertRaises(RuntimeError):
            with db.transaction():
                db.insert("INSERT INTO groups (name, currency, created_at) VALUES ('a','USD','')")
                with db.transaction():
                    db.insert("INSERT INTO groups (name, currency, created_at) "
                              "VALUES ('b','USD','')")
                raise RuntimeError("boom")
        self.assertEqual(db.scalar("SELECT COUNT(*) FROM groups"), 0)


class MemberRepositoryTests(SplitpotTestCase):
    def test_names_are_unique_per_group_ignoring_case(self):
        group, _ = self.make_group(members=["Ana"])
        with self.assertRaises(Conflict):
            self.sp.member_repo.create(group.id, "ANA")
        other, _ = self.make_group(name="Other", members=["Ana"])
        self.assertEqual(len(self.sp.member_repo.list_for_group(other.id)), 1)

    def test_require_checks_the_group(self):
        group, ids = self.make_group()
        other, _ = self.make_group(name="Other")
        with self.assertRaises(NotFound):
            self.sp.member_repo.require(other.id, ids["Ana"])

    def test_has_history(self):
        group, ids = self.make_group()
        self.assertFalse(self.sp.member_repo.has_history(ids["Ana"]))
        self.add_expense(group.id, ids["Ana"], split={"method": "equal", "members": [ids["Ana"]]})
        self.assertTrue(self.sp.member_repo.has_history(ids["Ana"]))
        self.assertFalse(self.sp.member_repo.has_history(ids["Ben"]))


class ExpenseRepositoryTests(SplitpotTestCase):
    def setUp(self):
        super().setUp()
        self.group, self.ids = self.make_group()
        a, b = self.ids["Ana"], self.ids["Ben"]
        self.add_expense(self.group.id, a, "30.00", "2026-02-27T10:00", category="food")
        self.add_expense(self.group.id, a, "60.00", "2026-03-05T12:00", category="food")
        self.add_expense(self.group.id, b, "90.00", "2026-03-20T18:30", category="travel",
                         split={"method": "equal", "members": [a, b]})
        self.add_expense(self.group.id, b, "12.00", "2026-04-02T09:00", category="food",
                         split={"method": "equal", "members": [b]})

    def descriptions(self, expenses):
        return [e.spent_on for e in expenses]

    def test_newest_first(self):
        expenses = self.sp.expense_repo.list(self.group.id)
        self.assertEqual(self.descriptions(expenses),
                         ["2026-04-02", "2026-03-20", "2026-03-05", "2026-02-27"])

    def test_date_range(self):
        filters = ExpenseFilter(date_from=date(2026, 3, 1), date_to=date(2026, 3, 25))
        expenses = self.sp.expense_repo.list(self.group.id, filters)
        self.assertEqual(self.descriptions(expenses), ["2026-03-20", "2026-03-05"])
        self.assertEqual(self.sp.expense_repo.count(self.group.id, filters), 2)
        self.assertEqual(self.sp.expense_repo.total(self.group.id, filters), 15000)

    def test_open_ended_ranges(self):
        since = ExpenseFilter(date_from=date(2026, 3, 6))
        self.assertEqual(self.sp.expense_repo.count(self.group.id, since), 2)
        until = ExpenseFilter(date_to=date(2026, 3, 1))
        self.assertEqual(self.sp.expense_repo.count(self.group.id, until), 1)

    def test_category(self):
        filters = ExpenseFilter(category="food")
        self.assertEqual(self.sp.expense_repo.count(self.group.id, filters), 3)

    def test_member_matches_payer_or_share(self):
        cleo = ExpenseFilter(member_id=self.ids["Cleo"])
        # Cleo shares the two equal splits between everyone, never pays.
        self.assertEqual(self.sp.expense_repo.count(self.group.id, cleo), 2)
        ben = ExpenseFilter(member_id=self.ids["Ben"])
        self.assertEqual(self.sp.expense_repo.count(self.group.id, ben), 4)

    def test_limit_and_offset(self):
        page = self.sp.expense_repo.list(self.group.id, limit=2, offset=1)
        self.assertEqual(self.descriptions(page), ["2026-03-20", "2026-03-05"])

    def test_shares_are_loaded(self):
        expense = self.sp.expense_repo.list(self.group.id)[1]
        self.assertEqual({s.member_id for s in expense.shares},
                         {self.ids["Ana"], self.ids["Ben"]})
        self.assertEqual(expense.share_for(self.ids["Ana"]), 4500)

    def test_delete_is_scoped_to_group(self):
        other, _ = self.make_group(name="Other")
        expense = self.sp.expense_repo.list(self.group.id)[0]
        self.assertFalse(self.sp.expense_repo.delete(other.id, expense.id))
        self.assertTrue(self.sp.expense_repo.delete(self.group.id, expense.id))
        self.assertIsNone(self.sp.expense_repo.get(self.group.id, expense.id))


if __name__ == "__main__":
    unittest.main()
