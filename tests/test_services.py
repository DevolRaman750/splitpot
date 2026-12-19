import re
import unittest

from splitpot.errors import Conflict, NotFound, ValidationError

from tests.helpers import SplitpotTestCase


class GroupServiceTests(SplitpotTestCase):
    def test_create_with_members(self):
        group, ids = self.make_group(currency="eur")
        self.assertEqual(group.currency, "EUR")
        self.assertEqual(list(ids), ["Ana", "Ben", "Cleo"])

    def test_default_currency_comes_from_settings(self):
        group = self.sp.groups.create({"name": "Trip"})
        self.assertEqual(group.currency, "USD")

    def test_whitespace_in_names_is_tidied(self):
        group = self.sp.groups.create({"name": "  Summer   trip  "})
        self.assertEqual(group.name, "Summer trip")

    def test_invalid_input(self):
        for body in ({}, {"name": ""}, {"name": "x" * 81}, {"name": "A", "currency": "ABC"},
                     {"name": "A", "members": "Ana"}, [], "name"):
            with self.subTest(body=body):
                with self.assertRaises(ValidationError):
                    self.sp.groups.create(body)

    def test_failed_create_leaves_nothing_behind(self):
        with self.assertRaises(Conflict):
            self.sp.groups.create({"name": "Dupes", "members": ["Ana", "ana"]})
        self.assertEqual(self.sp.group_repo.list(), [])

    def test_detail(self):
        group, ids = self.make_group()
        self.add_expense(group.id, ids["Ana"], "30.00")
        detail = self.sp.groups.detail(group.id)
        self.assertEqual(detail["expense_count"], 1)
        self.assertEqual(detail["total_spent"], "30.00")
        self.assertEqual(detail["total_spent_display"], "$30.00")
        self.assertEqual(len(detail["members"]), 3)

    def test_remove_member(self):
        group, ids = self.make_group()
        self.sp.groups.remove_member(group.id, ids["Cleo"])
        self.assertEqual(len(self.sp.member_repo.list_for_group(group.id)), 2)

    def test_cannot_remove_member_with_history(self):
        group, ids = self.make_group()
        self.add_expense(group.id, ids["Ana"], "30.00")
        with self.assertRaises(Conflict):
            self.sp.groups.remove_member(group.id, ids["Cleo"])

    def test_add_member_validates_email(self):
        group, _ = self.make_group()
        member = self.sp.groups.add_member(group.id, {"name": "Dee", "email": "Dee@Example.com"})
        self.assertEqual(member.email, "dee@example.com")
        with self.assertRaises(ValidationError):
            self.sp.groups.add_member(group.id, {"name": "Eve", "email": "not-an-email"})

    def test_missing_group(self):
        with self.assertRaises(NotFound):
            self.sp.groups.detail(999)


class ExpenseServiceTests(SplitpotTestCase):
    def setUp(self):
        super().setUp()
        self.group, self.ids = self.make_group()

    def test_add_expense(self):
        expense = self.add_expense(self.group.id, self.ids["Ben"], "45.00", category="food")
        self.assertEqual(expense.amount, 4500)
        self.assertEqual(expense.split_method, "equal")
        self.assertEqual(expense.category, "food")
        self.assertEqual(sum(s.amount for s in expense.shares), 4500)

    def test_spent_at_defaults_to_today(self):
        expense = self.sp.expenses.add(self.group.id, {
            "description": "Coffee", "amount": "3.00", "paid_by": self.ids["Ana"],
        })
        self.assertRegex(expense.spent_at, re.compile(r"^\d{4}-\d{2}-\d{2}T00:00:00$"))

    def test_rejects_other_currency(self):
        with self.assertRaises(ValidationError) as ctx:
            self.add_expense(self.group.id, self.ids["Ana"], currency="EUR")
        self.assertEqual(ctx.exception.field, "currency")

    def test_payer_must_be_in_group(self):
        other, other_ids = self.make_group(name="Other", members=["Zed"])
        with self.assertRaises(NotFound):
            self.add_expense(self.group.id, other_ids["Zed"])

    def test_invalid_fields(self):
        bad = [
            {"description": ""},
            {"amount": "-5"},
            {"amount": "abc"},
            {"category": "yachts"},
            {"spent_at": "last week"},
            {"paid_by": "Ana"},
        ]
        for override in bad:
            body = {"description": "Lunch", "amount": "30.00", "paid_by": self.ids["Ana"]}
            body.update(override)
            with self.subTest(override=override):
                with self.assertRaises(ValidationError):
                    self.sp.expenses.add(self.group.id, body)

    def test_delete_logs_activity(self):
        expense = self.add_expense(self.group.id, self.ids["Ana"], description="Taxi")
        self.sp.expenses.delete(self.group.id, expense.id)
        latest = self.sp.activity_repo.recent(self.group.id, 1)[0]
        self.assertEqual(latest.kind, "expense.deleted")
        self.assertIn("Taxi", latest.message)
        with self.assertRaises(NotFound):
            self.sp.expenses.get(self.group.id, expense.id)

    def test_list_page(self):
        for day in range(1, 7):
            self.add_expense(self.group.id, self.ids["Ana"], spent_at=f"2026-03-{day:02d}")
        expenses, page = self.sp.expenses.list_page(self.group.id, None, 2, 3)
        self.assertEqual([e.spent_on for e in expenses],
                         ["2026-03-03", "2026-03-02", "2026-03-01"])
        self.assertEqual(page.total, 6)
        self.assertFalse(page.has_next)


class SettlementServiceTests(SplitpotTestCase):
    def setUp(self):
        super().setUp()
        self.group, self.ids = self.make_group()

    def test_record(self):
        settlement = self.sp.settlements.record(self.group.id, {
            "from_member": self.ids["Ben"], "to_member": self.ids["Ana"], "amount": "10.00",
            "note": "cash",
        })
        self.assertEqual(settlement.amount, 1000)
        self.assertEqual(settlement.currency, "USD")
        latest = self.sp.activity_repo.recent(self.group.id, 1)[0]
        self.assertEqual(latest.message, "Ben paid Ana $10.00")

    def test_cannot_pay_yourself(self):
        with self.assertRaises(ValidationError):
            self.sp.settlements.record(self.group.id, {
                "from_member": self.ids["Ben"], "to_member": self.ids["Ben"], "amount": "1.00",
            })

    def test_delete_missing(self):
        with self.assertRaises(NotFound):
            self.sp.settlements.delete(self.group.id, 42)


if __name__ == "__main__":
    unittest.main()
