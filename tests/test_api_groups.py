import unittest

from tests.helpers import SplitpotTestCase


class GroupApiTests(SplitpotTestCase):
    def test_create_and_fetch(self):
        response = self.client.post("/api/groups", {"name": "Lisbon", "currency": "EUR",
                                                   "members": ["Ana", "Ben"]})
        self.assertEqual(response.status, 201, response.text)
        group = response.json()
        self.assertEqual(group["currency"], "EUR")
        self.assertEqual([m["name"] for m in group["members"]], ["Ana", "Ben"])

        fetched = self.client.get(f"/api/groups/{group['id']}").json()
        self.assertEqual(fetched["name"], "Lisbon")
        self.assertEqual(fetched["total_spent"], "0.00")

    def test_list_is_sorted_by_name(self):
        for name in ("zebra", "Alpha", "mango"):
            self.client.post("/api/groups", {"name": name})
        names = [g["name"] for g in self.client.get("/api/groups").json()["groups"]]
        self.assertEqual(names, ["Alpha", "mango", "zebra"])

    def test_rename_and_delete(self):
        group, _ = self.make_group()
        renamed = self.client.patch(f"/api/groups/{group.id}", {"name": "New name"})
        self.assertEqual(renamed.json()["name"], "New name")
        self.assertEqual(self.client.delete(f"/api/groups/{group.id}").status, 204)
        self.assertError(self.client.get(f"/api/groups/{group.id}"), 404, "not_found")

    def test_validation_error_shape(self):
        error = self.assertError(self.client.post("/api/groups", {"name": ""}), 422,
                                 "validation_error", "name")
        self.assertIn("required", error["message"])

    def test_bad_json(self):
        response = self.client.request("POST", "/api/groups", raw=b"{not json")
        self.assertError(response, 400, "bad_request")

    def test_unknown_route_and_method(self):
        self.assertError(self.client.get("/api/nothing"), 404, "not_found")
        self.assertError(self.client.request("PUT", "/api/groups"), 405, "method_not_allowed")

    def test_ids_must_be_numbers(self):
        self.assertError(self.client.get("/api/groups/abc"), 404)

    def test_activity_feed(self):
        group, _ = self.make_group()
        activity = self.client.get(f"/api/groups/{group.id}/activity").json()["activity"]
        self.assertEqual(activity[0]["message"], "Cleo joined the group")
        self.assertEqual(activity[-1]["kind"], "group.created")


class MemberApiTests(SplitpotTestCase):
    def test_add_list_remove(self):
        group, _ = self.make_group(members=["Ana"])
        created = self.client.post(f"/api/groups/{group.id}/members", {"name": "Ben"})
        self.assertEqual(created.status, 201)
        members = self.client.get(f"/api/groups/{group.id}/members").json()["members"]
        self.assertEqual([m["name"] for m in members], ["Ana", "Ben"])

        removed = self.client.delete(f"/api/groups/{group.id}/members/{created.json()['id']}")
        self.assertEqual(removed.status, 204)

    def test_duplicate_member(self):
        group, _ = self.make_group(members=["Ana"])
        self.assertError(self.client.post(f"/api/groups/{group.id}/members", {"name": "ana"}),
                         409, "conflict", "name")

    def test_member_of_other_group(self):
        group, _ = self.make_group()
        other, other_ids = self.make_group(name="Other", members=["Zed"])
        self.assertError(self.client.delete(f"/api/groups/{group.id}/members/{other_ids['Zed']}"),
                         404)


if __name__ == "__main__":
    unittest.main()
