from __future__ import annotations

from ...pagination import read_page_params
from ...services.expenses import parse_expense_filter
from ..http import Request, Response, json_response, no_content
from ..router import Router


def register(router: Router, sp) -> None:
    @router.route("GET", "/api/groups/{group_id:int}/expenses")
    def list_expenses(req: Request) -> Response:
        filters = parse_expense_filter(req.query)
        number, size = read_page_params(
            req.query,
            default_size=sp.settings.page_size,
            max_size=sp.settings.max_page_size,
        )
        expenses, page = sp.expenses.list_page(req.params["group_id"], filters, number, size)
        return json_response({
            "expenses": [e.to_dict() for e in expenses],
            "pagination": page.to_dict(),
        })

    @router.route("POST", "/api/groups/{group_id:int}/expenses")
    def add_expense(req: Request) -> Response:
        expense = sp.expenses.add(req.params["group_id"], req.json())
        return json_response(expense.to_dict(), status=201)

    @router.route("GET", "/api/groups/{group_id:int}/expenses/{expense_id:int}")
    def get_expense(req: Request) -> Response:
        expense = sp.expenses.get(req.params["group_id"], req.params["expense_id"])
        return json_response(expense.to_dict())

    @router.route("DELETE", "/api/groups/{group_id:int}/expenses/{expense_id:int}")
    def delete_expense(req: Request) -> Response:
        sp.expenses.delete(req.params["group_id"], req.params["expense_id"])
        return no_content()
