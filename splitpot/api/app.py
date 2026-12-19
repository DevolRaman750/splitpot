from __future__ import annotations

import logging

from ..errors import SplitpotError
from ..services import Splitpot
from .handlers import balances, expenses, groups, members, meta, reports, settlements
from .http import Request, Response, error_response, json_response
from .router import Router

log = logging.getLogger("splitpot.api")

HANDLER_MODULES = (meta, groups, members, expenses, settlements, balances, reports)


class ApiApp:
    """Turns a ``Request`` into a ``Response``. Has no knowledge of sockets."""

    def __init__(self, splitpot: Splitpot) -> None:
        self.splitpot = splitpot
        self.router = Router()
        for module in HANDLER_MODULES:
            module.register(self.router, splitpot)

    def handle(self, request: Request) -> Response:
        try:
            handler, params = self.router.match(request.method, request.path)
            request.params = params
            return handler(request)
        except SplitpotError as error:
            return error_response(error)
        except Exception:  # pragma: no cover - logged and hidden from clients
            log.exception("unhandled error for %s %s", request.method, request.path)
            return json_response(
                {"error": {"code": "internal_error", "message": "something went wrong"}},
                status=500,
            )
