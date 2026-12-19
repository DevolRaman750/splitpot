from __future__ import annotations

from typing import List, Optional

from ..db import Database
from ..errors import NotFound
from ..models import Group
from ..timeutil import now_iso


def _row_to_group(row) -> Group:
    return Group(id=row["id"], name=row["name"], currency=row["currency"],
                 created_at=row["created_at"])


class GroupRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, name: str, currency: str) -> Group:
        created_at = now_iso()
        group_id = self.db.insert(
            "INSERT INTO groups (name, currency, created_at) VALUES (?, ?, ?)",
            (name, currency, created_at),
        )
        return Group(id=group_id, name=name, currency=currency, created_at=created_at)

    def get(self, group_id: int) -> Optional[Group]:
        row = self.db.query_one("SELECT * FROM groups WHERE id = ?", (group_id,))
        return None if row is None else _row_to_group(row)

    def require(self, group_id: int) -> Group:
        group = self.get(group_id)
        if group is None:
            raise NotFound(f"group {group_id} does not exist")
        return group

    def list(self) -> List[Group]:
        rows = self.db.query("SELECT * FROM groups ORDER BY name COLLATE NOCASE, id")
        return [_row_to_group(r) for r in rows]

    def rename(self, group_id: int, name: str) -> Group:
        self.require(group_id)
        self.db.execute("UPDATE groups SET name = ? WHERE id = ?", (name, group_id))
        return self.require(group_id)

    def delete(self, group_id: int) -> None:
        self.require(group_id)
        self.db.execute("DELETE FROM groups WHERE id = ?", (group_id,))
