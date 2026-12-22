import unittest

from tests.helpers import SplitpotTestCase


class BalanceApiTests(SplitpotTestCase):
    def test_balances(self):
        group, ids = self.make_group()
        self.add_expense(group.id, ids["Ana"], "90.00")
        self.sp.settlements.record(group.id, {"from_member": ids["Ben"],
                                              "to_member": ids["Ana"], "amount": "30.00"})
        body = self.client.get(f"/api/groups/{group.id}/balances").json()
        self.assertEqual(body["currency"], "USD")
        by_name = {b["name"]: b for b in body["balances"]}
        self.assertEqual(by_name["Ana"]["net"], "30.00")
        self.assertEqual(by_name["Ana"]["status"], "owed")
        self.assertEqual(by_name["Ben"]["status"], "settled")
        self.assertEqual(by_name["Cleo"]["net"], "-30.00")
        self.assertEqual(by_name["Cleo"]["net_display"], "-$30.00")


class MonthlyReportTests(SplitpotTestCase):
    def setUp(self):
        super().setUp()
        self.group, self.ids = self.make_group()
        a, b = self.ids["Ana"], self.ids["Ben"]
        self.add_expense(self.group.id, a, "60.00", "2026-03-03T09:00", category="groceries")
        self.add_expense(self.group.id, b, "90.00", "2026-03-14T20:00", category="food",
                         description="Birthday dinner")
        self.add_expense(self.group.id, a, "30.00", "2026-03-22T13:00", category="food")
        self.add_expense(self.group.id, b, "300.00", "2026-04-08T10:00", category="travel")

    def test_monthly_totals(self):
        report = self.client.get(
            f"/api/groups/{self.group.id}/reports/monthly?month=2026-03").json()
        self.assertEqual(report["from"], "2026-03-01")
        self.assertEqual(report["to"], "2026-03-31")
        self.assertEqual(report["expense_count"], 3)
        self.assertEqual(report["total"], "180.00")
        self.assertEqual(report["by_category"], [
            {"category": "food", "total": "120.00"},
            {"category": "groceries", "total": "60.00"},
        ])
        self.assertEqual(report["largest_expense"]["description"], "Birthday dinner")

    def test_monthly_totals_include_the_last_day(self):
        group, ids = self.make_group("Month boundary")
        for timestamp in ("2026-03-15T12:00", "2026-03-31", "2026-03-31T23:59:59",
                          "2026-04-01"):
            self.add_expense(group.id, ids["Ana"], "10.00", timestamp)

        response = self.client.get(f"/api/groups/{group.id}/reports/monthly?month=2026-03")
        self.assertEqual(response.status, 200, response.text)
        report = response.json()
        self.assertEqual(report["expense_count"], 3)
        self.assertEqual(report["total"], "30.00")

    def test_by_member(self):
        report = self.sp.reports.monthly(self.group.id, 2026, 3)
        rows = {r["name"]: r for r in report["by_member"]}
        self.assertEqual(rows["Ana"]["paid"], "90.00")
        self.assertEqual(rows["Ben"]["paid"], "90.00")
        self.assertEqual(rows["Cleo"]["paid"], "0.00")
        self.assertEqual(rows["Cleo"]["share"], "60.00")

    def test_empty_month(self):
        report = self.sp.reports.monthly(self.group.id, 2026, 1)
        self.assertEqual(report["expense_count"], 0)
        self.assertEqual(report["total"], "0.00")
        self.assertIsNone(report["largest_expense"])

    def test_month_parameter_is_required(self):
        self.assertError(self.client.get(f"/api/groups/{self.group.id}/reports/monthly"), 422)
        self.assertError(
            self.client.get(f"/api/groups/{self.group.id}/reports/monthly?month=2026-13"), 422)

    def test_category_report(self):
        body = self.client.get(f"/api/groups/{self.group.id}/reports/categories").json()
        self.assertEqual(body["categories"][0], {"category": "travel", "total": "300.00"})


class MetaApiTests(SplitpotTestCase):
    def test_health(self):
        body = self.client.get("/api/health").json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["schema_version"], body["expected_schema_version"])

    def test_meta(self):
        body = self.client.get("/api/meta").json()
        self.assertIn("EUR", [c["code"] for c in body["currencies"]])
        self.assertIn("groceries", body["categories"])
        self.assertEqual(body["split_methods"], ["equal", "exact", "percent", "shares"])


if __name__ == "__main__":
    unittest.main()
