"""Shared test fixtures: an in-memory app and a socket-free API client."""

from __future__ import annotations

import json
import unittest
from typing import Any, Dict, Iterable, Optional, Tuple

from splitpot.api import ApiApp, Request, Response
from splitpot.config import Settings
from splitpot.db import Database
from splitpot.models import Group
from splitpot.services import Splitpot


def make_app(**settings: Any) -> Splitpot:
    db = Database(":memory:")
    db.migrate()
    return Splitpot(db, Settings(db_path=":memory:", **settings))


class ApiClient:
    def __init__(self, api: ApiApp) -> None:
        self.api = api

    def request(self, method: str, path: str, body: Any = None,
                raw: Optional[bytes] = None) -> Response:
        if raw is None:
            raw = b"" if body is None else json.dumps(body).encode("utf-8")
        return self.api.handle(Request.build(method, path, body=raw))

    def get(self, path: str) -> Response:
        return self.request("GET", path)

    def post(self, path: str, body: Any = None) -> Response:
        return self.request("POST", path, body)

    def patch(self, path: str, body: Any = None) -> Response:
        return self.request("PATCH", path, body)

    def delete(self, path: str) -> Response:
        return self.request("DELETE", path)


class SplitpotTestCase(unittest.TestCase):
    settings: Dict[str, Any] = {}

    def setUp(self) -> None:
        self.sp = make_app(**self.settings)
        self.addCleanup(self.sp.close)
        self.client = ApiClient(ApiApp(self.sp))

    def make_group(self, name: str = "Flat", currency: str = "USD",
                   members: Iterable[str] = ("Ana", "Ben", "Cleo")) -> Tuple[Group, Dict[str, int]]:
        group = self.sp.groups.create({"name": name, "currency": currency,
                                       "members": list(members)})
        ids = {m.name: m.id for m in self.sp.member_repo.list_for_group(group.id)}
        return group, ids

    def add_expense(self, group_id: int, paid_by: int, amount: str = "30.00",
                    spent_at: str = "2026-03-10T12:00", **extra: Any):
        body = {"description": extra.pop("description", "Lunch"), "amount": amount,
                "paid_by": paid_by, "spent_at": spent_at}
        body.update(extra)
        return self.sp.expenses.add(group_id, body)

    def assertError(self, response: Response, status: int, code: Optional[str] = None,
                    field: Optional[str] = None) -> Dict[str, Any]:
        self.assertEqual(response.status, status, response.text)
        error = response.json()["error"]
        if code is not None:
            self.assertEqual(error["code"], code)
        if field is not None:
            self.assertEqual(error.get("field"), field)
        return error
