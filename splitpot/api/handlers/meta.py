from __future__ import annotations

from ... import __version__
from ...db import SCHEMA_VERSION
from ...models import CATEGORIES, SPLIT_METHODS
from ...money import CURRENCIES
from ..http import Request, Response, json_response
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/health")
    def health(req: Request) -> Response:
        return json_response({
            "status": "ok",
            "version": __version__,
            "schema_version": sp.db.current_version(),
            "expected_schema_version": SCHEMA_VERSION,
        })

    @router.route("GET", "/api/meta")
    def meta(req: Request) -> Response:
        return json_response({
            "currencies": [
                {"code": c.code, "symbol": c.symbol, "decimals": c.decimals}
                for c in CURRENCIES.values()
            ],
            "categories": list(CATEGORIES),
            "split_methods": list(SPLIT_METHODS),
            "default_currency": sp.settings.default_currency,
            "page_size": sp.settings.page_size,
        })
