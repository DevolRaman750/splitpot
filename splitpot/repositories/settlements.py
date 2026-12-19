from __future__ import annotations

from typing import List, Optional

from ..db import Database
from ..models import Settlement


def _row_to_settlement(row) -> Settlement:
    return Settlement(
        id=row["id"],
        group_id=row["group_id"],
        from_member=row["from_member"],
        to_member=row["to_member"],
        amount=row["amount"],
        currency=row["currency"],
        settled_at=row["settled_at"],
        note=row["note"],
    )


class SettlementRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add(self, *, group_id: int, from_member: int, to_member: int, amount: int,
            currency: str, settled_at: str, note: Optional[str]) -> Settlement:
        settlement_id = self.db.insert(
            """
            INSERT INTO settlements (group_id, from_member, to_member, amount, currency,
                                     settled_at, note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (group_id, from_member, to_member, amount, currency, settled_at, note),
        )
        return Settlement(id=settlement_id, group_id=group_id, from_member=from_member,
                          to_member=to_member, amount=amount, currency=currency,
                          settled_at=settled_at, note=note)

    def list_for_group(self, group_id: int) -> List[Settlement]:
        rows = self.db.query(
            "SELECT * FROM settlements WHERE group_id = ? ORDER BY settled_at DESC, id DESC",
            (group_id,),
        )
        return [_row_to_settlement(r) for r in rows]

    def delete(self, group_id: int, settlement_id: int) -> bool:
        cursor = self.db.execute(
            "DELETE FROM settlements WHERE id = ? AND group_id = ?", (settlement_id, group_id)
        )
        return cursor.rowcount > 0
