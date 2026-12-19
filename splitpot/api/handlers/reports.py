from __future__ import annotations

from ...timeutil import parse_month
from ..http import Request, Response, json_response
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups/{group_id:int}/reports/monthly")
    def monthly(req: Request) -> Response:
        year, month = parse_month(req.query.get("month"))
        return json_response(sp.reports.monthly(req.params["group_id"], year, month))

    @router.route("GET", "/api/groups/{group_id:int}/reports/categories")
    def categories(req: Request) -> Response:
        return json_response(sp.reports.categories(req.params["group_id"]))
