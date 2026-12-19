from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING, Dict

from ..money import format_amount, to_plain
from ..repositories import ExpenseFilter
from ..timeutil import month_bounds

if TYPE_CHECKING:  # pragma: no cover
    from .app import Splitpot


class ReportService:
    def __init__(self, app: "Splitpot") -> None:
        self.app = app

    def monthly(self, group_id: int, year: int, month: int) -> dict:
        """Spending for one calendar month: totals by category and by member."""
        group = self.app.group_repo.require(group_id)
        first, last = month_bounds(year, month)
        expenses = self.app.expense_repo.list(
            group_id, ExpenseFilter(date_from=first, date_to=last)
        )
        names = {m.id: m.name for m in self.app.member_repo.list_for_group(group_id)}
        cur = group.currency

        total = 0
        by_category: Dict[str, int] = defaultdict(int)
        paid_by: Dict[int, int] = defaultdict(int)
        share_of: Dict[int, int] = defaultdict(int)
        for expense in expenses:
            total += expense.amount
            by_category[expense.category] += expense.amount
            paid_by[expense.paid_by] += expense.amount
            for share in expense.shares:
                share_of[share.member_id] += share.amount

        largest = max(expenses, key=lambda e: (e.amount, -e.id), default=None)
        return {
            "group_id": group_id,
            "month": f"{year:04d}-{month:02d}",
            "from": first.isoformat(),
            "to": last.isoformat(),
            "currency": cur,
            "expense_count": len(expenses),
            "total": to_plain(total, cur),
            "total_display": format_amount(total, cur),
            "by_category": [
                {"category": cat, "total": to_plain(amount, cur)}
                for cat, amount in sorted(by_category.items(), key=lambda kv: (-kv[1], kv[0]))
            ],
            "by_member": [
                {
                    "member_id": member_id,
                    "name": names.get(member_id, f"member {member_id}"),
                    "paid": to_plain(paid_by.get(member_id, 0), cur),
                    "share": to_plain(share_of.get(member_id, 0), cur),
                }
                for member_id in sorted(set(paid_by) | set(share_of))
            ],
            "largest_expense": None if largest is None else {
                "id": largest.id,
                "description": largest.description,
                "amount": to_plain(largest.amount, cur),
                "spent_at": largest.spent_at,
            },
        }

    def categories(self, group_id: int) -> dict:
        """All-time spending per category."""
        group = self.app.group_repo.require(group_id)
        totals: Dict[str, int] = defaultdict(int)
        for expense in self.app.expense_repo.list(group_id):
            totals[expense.category] += expense.amount
        return {
            "group_id": group_id,
            "currency": group.currency,
            "categories": [
                {"category": cat, "total": to_plain(amount, group.currency)}
                for cat, amount in sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
            ],
        }
