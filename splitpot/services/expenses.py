from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Mapping, Optional

from ..errors import NotFound, ValidationError
from ..models import CATEGORIES, Expense
from ..money import format_amount, get_currency, parse_amount
from ..pagination import Page, make_page
from ..repositories import ExpenseFilter
from ..splitting import build_shares
from ..timeutil import normalize_spent_at, now_iso, optional_date
from ..validation import choice, query_int, require_id, require_object, require_str

if TYPE_CHECKING:  # pragma: no cover
    from .app import Splitpot


def parse_expense_filter(query: Mapping[str, str]) -> ExpenseFilter:
    """Read ``from``, ``to``, ``category`` and ``member`` from a query string.

    ``from`` and ``to`` are calendar dates and both ends are inclusive, so
    ``from=2026-03-01&to=2026-03-31`` means "all of March".
    """
    date_from = optional_date(query.get("from"), "from")
    date_to = optional_date(query.get("to"), "to")
    if date_from and date_to and date_from > date_to:
        raise ValidationError("from must be on or before to", field="from")
    category = query.get("category") or None
    if category is not None and category not in CATEGORIES:
        raise ValidationError(f"category must be one of {', '.join(CATEGORIES)}",
                              field="category")
    return ExpenseFilter(
        date_from=date_from,
        date_to=date_to,
        category=category,
        member_id=query_int(query, "member"),
    )


class ExpenseService:
    def __init__(self, app: "Splitpot") -> None:
        self.app = app

    def add(self, group_id: int, body: Any) -> Expense:
        group = self.app.group_repo.require(group_id)
        body = require_object(body)

        description = require_str(body, "description", max_len=140)
        currency = get_currency(body.get("currency") or group.currency).code
        if currency != group.currency:
            raise ValidationError(
                f"this group uses {group.currency}; expenses in {currency} are not supported yet",
                field="currency",
            )
        amount = parse_amount(body.get("amount"), currency)
        paid_by = require_id(body, "paid_by")
        self.app.member_repo.require(group_id, paid_by)
        category = choice(body, "category", CATEGORIES, "general")
        spent_at = normalize_spent_at(body.get("spent_at") or now_iso()[:10])

        member_ids = self.app.member_repo.ids_for_group(group_id)
        method, shares = build_shares(body.get("split"), amount, currency, member_ids)

        with self.app.db.transaction():
            expense = self.app.expense_repo.add(
                group_id=group_id,
                description=description,
                amount=amount,
                currency=currency,
                paid_by=paid_by,
                category=category,
                split_method=method,
                spent_at=spent_at,
                shares=shares,
            )
            payer = self.app.member_repo.get(paid_by)
            self.app.activity_repo.log(
                group_id,
                "expense.added",
                f"{payer.name if payer else 'Someone'} added \u201c{description}\u201d "
                f"({format_amount(amount, currency)})",
            )
        return expense

    def get(self, group_id: int, expense_id: int) -> Expense:
        self.app.group_repo.require(group_id)
        expense = self.app.expense_repo.get(group_id, expense_id)
        if expense is None:
            raise NotFound(f"expense {expense_id} does not exist in group {group_id}")
        return expense

    def delete(self, group_id: int, expense_id: int) -> None:
        expense = self.get(group_id, expense_id)
        with self.app.db.transaction():
            self.app.expense_repo.delete(group_id, expense_id)
            self.app.activity_repo.log(
                group_id, "expense.deleted", f"\u201c{expense.description}\u201d was deleted"
            )

    def list_page(self, group_id: int, filters: Optional[ExpenseFilter],
                  page_number: int, page_size: int) -> tuple:
        """Return ``(expenses, page)`` for one page of a group's expenses."""
        self.app.group_repo.require(group_id)
        total = self.app.expense_repo.count(group_id, filters)
        page: Page = make_page(page_number, page_size, total)
        expenses = self.app.expense_repo.list(
            group_id, filters, limit=page.size, offset=page.offset
        )
        return expenses, page

    def list_all(self, group_id: int, filters: Optional[ExpenseFilter] = None) -> List[Expense]:
        self.app.group_repo.require(group_id)
        return self.app.expense_repo.list(group_id, filters)
