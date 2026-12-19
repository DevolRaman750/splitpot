from __future__ import annotations

from ..http import Request, Response, json_response, no_content
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups")
    def list_groups(req: Request) -> Response:
        return json_response({"groups": sp.groups.list()})

    @router.route("POST", "/api/groups")
    def create_group(req: Request) -> Response:
        group = sp.groups.create(req.json())
        return json_response(sp.groups.detail(group.id), status=201)

    @router.route("GET", "/api/groups/{group_id:int}")
    def get_group(req: Request) -> Response:
        return json_response(sp.groups.detail(req.params["group_id"]))

    @router.route("PATCH", "/api/groups/{group_id:int}")
    def rename_group(req: Request) -> Response:
        group = sp.groups.rename(req.params["group_id"], req.json())
        return json_response(sp.groups.detail(group.id))

    @router.route("DELETE", "/api/groups/{group_id:int}")
    def delete_group(req: Request) -> Response:
        sp.groups.delete(req.params["group_id"])
        return no_content()

    @router.route("GET", "/api/groups/{group_id:int}/activity")
    def activity(req: Request) -> Response:
        return json_response({"activity": sp.groups.recent_activity(req.params["group_id"])})
