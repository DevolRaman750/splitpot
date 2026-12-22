import unittest

from tests.helpers import SplitpotTestCase


class ExpenseApiTests(SplitpotTestCase):
    def setUp(self):
        super().setUp()
        self.group, self.ids = self.make_group()
        self.base = f"/api/groups/{self.group.id}/expenses"

    def test_create_get_delete(self):
        response = self.client.post(self.base, {
            "description": "Groceries", "amount": "45.30", "paid_by": self.ids["Ana"],
            "category": "groceries", "spent_at": "2026-03-10",
            "split": {"method": "exact", "amounts": {
                str(self.ids["Ana"]): "15.30", str(self.ids["Ben"]): "30.00"}},
        })
        self.assertEqual(response.status, 201, response.text)
        expense = response.json()
        self.assertEqual(expense["amount"], "45.30")
        self.assertEqual(expense["amount_display"], "$45.30")
        self.assertEqual(expense["spent_at"], "2026-03-10T00:00:00")
        self.assertEqual(expense["shares"], [
            {"member_id": self.ids["Ana"], "amount": "15.30"},
            {"member_id": self.ids["Ben"], "amount": "30.00"},
        ])

        url = f"{self.base}/{expense['id']}"
        self.assertEqual(self.client.get(url).json()["description"], "Groceries")
        self.assertEqual(self.client.delete(url).status, 204)
        self.assertError(self.client.get(url), 404)

    def test_validation_errors(self):
        response = self.client.post(self.base, {"description": "x", "amount": "1.999",
                                                "paid_by": self.ids["Ana"]})
        self.assertError(response, 422, "validation_error", "amount")

        response = self.client.post(self.base, {
            "description": "x", "amount": "10.00", "paid_by": self.ids["Ana"],
            "split": {"method": "percent", "percents": {str(self.ids["Ana"]): 90}},
        })
        self.assertError(response, 422, "validation_error", "split")

    def test_pagination(self):
        for day in range(1, 21):
            self.add_expense(self.group.id, self.ids["Ana"], spent_at=f"2026-03-{day:02d}")

        first = self.client.get(f"{self.base}?per_page=10").json()
        self.assertEqual(len(first["expenses"]), 10)
        self.assertEqual(first["expenses"][0]["spent_at"], "2026-03-20T00:00:00")
        self.assertEqual(first["pagination"], {"page": 1, "per_page": 10, "total": 20,
                                               "pages": 2, "has_next": True,
                                               "has_prev": False})

        second = self.client.get(f"{self.base}?per_page=10&page=2").json()
        self.assertEqual(len(second["expenses"]), 10)
        self.assertEqual(second["expenses"][-1]["spent_at"], "2026-03-01T00:00:00")
        self.assertFalse(second["pagination"]["has_next"])

        self.assertError(self.client.get(f"{self.base}?per_page=10&page=3"), 422,
                         field="page")

    def test_default_page_size_comes_from_settings(self):
        for day in range(1, 4):
            self.add_expense(self.group.id, self.ids["Ana"], spent_at=f"2026-03-{day:02d}")
        body = self.client.get(self.base).json()
        self.assertEqual(body["pagination"]["per_page"], 20)
        self.assertEqual(len(body["expenses"]), 3)

    def test_per_page_limit(self):
        self.assertError(self.client.get(f"{self.base}?per_page=500"), 422, field="per_page")

    def test_filters(self):
        self.add_expense(self.group.id, self.ids["Ana"], spent_at="2026-03-02", category="food")
        self.add_expense(self.group.id, self.ids["Ben"], spent_at="2026-03-12",
                         category="transport")
        self.add_expense(self.group.id, self.ids["Ben"], spent_at="2026-04-12", category="food")

        march = self.client.get(f"{self.base}?from=2026-03-01&to=2026-03-15").json()
        self.assertEqual(march["pagination"]["total"], 2)

        food = self.client.get(f"{self.base}?category=food").json()
        self.assertEqual([e["spent_at"][:10] for e in food["expenses"]],
                         ["2026-04-12", "2026-03-02"])

    def test_date_range_includes_the_entire_last_day(self):
        for timestamp in ("2026-03-30T23:59:59", "2026-03-31",
                          "2026-03-31T23:59:59", "2026-04-01"):
            self.add_expense(self.group.id, self.ids["Ana"], spent_at=timestamp)

        response = self.client.get(f"{self.base}?from=2026-03-31&to=2026-03-31")
        self.assertEqual(response.status, 200, response.text)
        body = response.json()
        self.assertEqual([e["spent_at"] for e in body["expenses"]],
                         ["2026-03-31T23:59:59", "2026-03-31T00:00:00"])
        self.assertEqual(body["pagination"]["total"], 2)

    def test_bad_filters(self):
        self.assertError(self.client.get(f"{self.base}?from=2026-04-01&to=2026-03-01"), 422,
                         field="from")
        self.assertError(self.client.get(f"{self.base}?from=01-04-2026"), 422, field="from")
        self.assertError(self.client.get(f"{self.base}?category=yachts"), 422,
                         field="category")
        self.assertError(self.client.get(f"{self.base}?member=abc"), 422, field="member")

    def test_unknown_group(self):
        self.assertError(self.client.get("/api/groups/999/expenses"), 404)


class SettlementApiTests(SplitpotTestCase):
    def test_record_list_delete(self):
        group, ids = self.make_group()
        base = f"/api/groups/{group.id}/settlements"
        created = self.client.post(base, {"from_member": ids["Ben"], "to_member": ids["Ana"],
                                          "amount": "12.00", "settled_at": "2026-03-05"})
        self.assertEqual(created.status, 201, created.text)
        listed = self.client.get(base).json()["settlements"]
        self.assertEqual(listed[0]["amount_display"], "$12.00")
        self.assertEqual(self.client.delete(f"{base}/{created.json()['id']}").status, 204)
        self.assertEqual(self.client.get(base).json()["settlements"], [])


if __name__ == "__main__":
    unittest.main()
