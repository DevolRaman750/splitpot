from __future__ import annotations

from ..http import Request, Response, json_response, no_content
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups/{group_id:int}/members")
    def list_members(req: Request) -> Response:
        group_id = req.params["group_id"]
        sp.group_repo.require(group_id)
        members = sp.member_repo.list_for_group(group_id)
        return json_response({"members": [m.to_dict() for m in members]})

    @router.route("POST", "/api/groups/{group_id:int}/members")
    def add_member(req: Request) -> Response:
        member = sp.groups.add_member(req.params["group_id"], req.json())
        return json_response(member.to_dict(), status=201)

    @router.route("DELETE", "/api/groups/{group_id:int}/members/{member_id:int}")
    def remove_member(req: Request) -> Response:
        sp.groups.remove_member(req.params["group_id"], req.params["member_id"])
        return no_content()
