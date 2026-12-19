from __future__ import annotations

from ..http import Request, Response, json_response, no_content
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups/{group_id:int}/settlements")
    def list_settlements(req: Request) -> Response:
        settlements = sp.settlements.list(req.params["group_id"])
        return json_response({"settlements": [s.to_dict() for s in settlements]})

    @router.route("POST", "/api/groups/{group_id:int}/settlements")
    def record_settlement(req: Request) -> Response:
        settlement = sp.settlements.record(req.params["group_id"], req.json())
        return json_response(settlement.to_dict(), status=201)

    @router.route("DELETE", "/api/groups/{group_id:int}/settlements/{settlement_id:int}")
    def delete_settlement(req: Request) -> Response:
        sp.settlements.delete(req.params["group_id"], req.params["settlement_id"])
        return no_content()
