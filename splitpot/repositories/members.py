from __future__ import annotations

import sqlite3
from typing import List, Optional

from ..db import Database
from ..errors import Conflict, NotFound
from ..models import Member
from ..timeutil import now_iso


def _row_to_member(row) -> Member:
    return Member(id=row["id"], group_id=row["group_id"], name=row["name"],
                  email=row["email"], created_at=row["created_at"])


class MemberRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, group_id: int, name: str, email: Optional[str] = None) -> Member:
        created_at = now_iso()
        try:
            member_id = self.db.insert(
                "INSERT INTO members (group_id, name, email, created_at) VALUES (?, ?, ?, ?)",
                (group_id, name, email, created_at),
            )
        except sqlite3.IntegrityError:
            raise Conflict(f"a member called {name!r} is already in this group",
                           field="name") from None
        return Member(id=member_id, group_id=group_id, name=name, email=email,
                      created_at=created_at)

    def get(self, member_id: int) -> Optional[Member]:
        row = self.db.query_one("SELECT * FROM members WHERE id = ?", (member_id,))
        return None if row is None else _row_to_member(row)

    def require(self, group_id: int, member_id: int) -> Member:
        member = self.get(member_id)
        if member is None or member.group_id != group_id:
            raise NotFound(f"member {member_id} is not in group {group_id}")
        return member

    def list_for_group(self, group_id: int) -> List[Member]:
        rows = self.db.query(
            "SELECT * FROM members WHERE group_id = ? ORDER BY id", (group_id,)
        )
        return [_row_to_member(r) for r in rows]

    def ids_for_group(self, group_id: int) -> List[int]:
        return [m.id for m in self.list_for_group(group_id)]

    def has_history(self, member_id: int) -> bool:
        """True if the member paid for, shares in, or settled any expense."""
        return bool(
            self.db.scalar(
                """
                SELECT EXISTS (SELECT 1 FROM expenses WHERE paid_by = :m)
                    OR EXISTS (SELECT 1 FROM expense_shares WHERE member_id = :m)
                    OR EXISTS (SELECT 1 FROM settlements
                               WHERE from_member = :m OR to_member = :m)
                """,
                {"m": member_id},
            )
        )

    def delete(self, member_id: int) -> None:
        self.db.execute("DELETE FROM members WHERE id = ?", (member_id,))
