from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Dict, Iterable, List, Optional, Tuple

from ..db import Database
from ..models import Expense, Share
from ..timeutil import now_iso


@dataclass
class ExpenseFilter:
    """Optional filters for listing expenses. Dates are inclusive."""

    date_from: Optional[date] = None
    date_to: Optional[date] = None
    category: Optional[str] = None
    member_id: Optional[int] = None

    def is_empty(self) -> bool:
        return not (self.date_from or self.date_to or self.category or self.member_id)


def _row_to_expense(row, shares: List[Share]) -> Expense:
    return Expense(
        id=row["id"],
        group_id=row["group_id"],
        description=row["description"],
        amount=row["amount"],
        currency=row["currency"],
        paid_by=row["paid_by"],
        category=row["category"],
        split_method=row["split_method"],
        spent_at=row["spent_at"],
        created_at=row["created_at"],
        shares=shares,
    )


class ExpenseRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    # -- writes -----------------------------------------------------------

    def add(self, *, group_id: int, description: str, amount: int, currency: str,
            paid_by: int, category: str, split_method: str, spent_at: str,
            shares: Iterable[Share]) -> Expense:
        shares = list(shares)
        created_at = now_iso()
        with self.db.transaction():
            expense_id = self.db.insert(
                """
                INSERT INTO expenses (group_id, description, amount, currency, paid_by,
                                      category, split_method, spent_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (group_id, description, amount, currency, paid_by, category,
                 split_method, spent_at, created_at),
            )
            for share in shares:
                self.db.execute(
                    "INSERT INTO expense_shares (expense_id, member_id, amount) VALUES (?, ?, ?)",
                    (expense_id, share.member_id, share.amount),
                )
        return Expense(
            id=expense_id, group_id=group_id, description=description, amount=amount,
            currency=currency, paid_by=paid_by, category=category,
            split_method=split_method, spent_at=spent_at, created_at=created_at,
            shares=shares,
        )

    def delete(self, group_id: int, expense_id: int) -> bool:
        cursor = self.db.execute(
            "DELETE FROM expenses WHERE id = ? AND group_id = ?", (expense_id, group_id)
        )
        return cursor.rowcount > 0

    # -- reads ------------------------------------------------------------

    def get(self, group_id: int, expense_id: int) -> Optional[Expense]:
        row = self.db.query_one(
            "SELECT * FROM expenses WHERE id = ? AND group_id = ?", (expense_id, group_id)
        )
        if row is None:
            return None
        return _row_to_expense(row, self._shares_for([expense_id]).get(expense_id, []))

    def list(self, group_id: int, filters: Optional[ExpenseFilter] = None, *,
             limit: Optional[int] = None, offset: int = 0) -> List[Expense]:
        """Newest first. ``limit``/``offset`` are used for pagination."""
        where, params = self._where(group_id, filters)
        sql = f"SELECT e.* FROM expenses e WHERE {where} ORDER BY e.spent_at DESC, e.id DESC"
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params += [limit, offset]
        rows = self.db.query(sql, params)
        shares = self._shares_for([r["id"] for r in rows])
        return [_row_to_expense(r, shares.get(r["id"], [])) for r in rows]

    def count(self, group_id: int, filters: Optional[ExpenseFilter] = None) -> int:
        where, params = self._where(group_id, filters)
        return int(self.db.scalar(f"SELECT COUNT(*) FROM expenses e WHERE {where}", params))

    def total(self, group_id: int, filters: Optional[ExpenseFilter] = None) -> int:
        where, params = self._where(group_id, filters)
        return int(self.db.scalar(
            f"SELECT COALESCE(SUM(e.amount), 0) FROM expenses e WHERE {where}", params
        ))

    # -- helpers ----------------------------------------------------------

    @staticmethod
    def _where(group_id: int, filters: Optional[ExpenseFilter]) -> Tuple[str, list]:
        clauses = ["e.group_id = ?"]
        params: list = [group_id]
        if filters is not None:
            if filters.date_from is not None:
                clauses.append("e.spent_at >= ?")
                params.append(filters.date_from.isoformat())
            if filters.date_to is not None:
                clauses.append("e.spent_at <= ?")
                # Stored timestamps are ISO text with second precision.
                params.append(filters.date_to.isoformat() + "T23:59:59")
            if filters.category:
                clauses.append("e.category = ?")
                params.append(filters.category)
            if filters.member_id is not None:
                clauses.append(
                    "(e.paid_by = ? OR EXISTS (SELECT 1 FROM expense_shares s "
                    "WHERE s.expense_id = e.id AND s.member_id = ? AND s.amount > 0))"
                )
                params += [filters.member_id, filters.member_id]
        return " AND ".join(clauses), params

    def _shares_for(self, expense_ids: List[int]) -> Dict[int, List[Share]]:
        if not expense_ids:
            return {}
        out: Dict[int, List[Share]] = {}
        # SQLite caps bound parameters, so look shares up in chunks.
        for start in range(0, len(expense_ids), 500):
            chunk = expense_ids[start:start + 500]
            marks = ",".join("?" for _ in chunk)
            rows = self.db.query(
                f"SELECT expense_id, member_id, amount FROM expense_shares "
                f"WHERE expense_id IN ({marks}) ORDER BY member_id",
                chunk,
            )
            for row in rows:
                out.setdefault(row["expense_id"], []).append(
                    Share(member_id=row["member_id"], amount=row["amount"])
                )
        return out
