from __future__ import annotations

from ..http import Request, Response, json_response
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups/{group_id:int}/balances")
    def balances(req: Request) -> Response:
        return json_response(sp.groups.balances_payload(req.params["group_id"]))
