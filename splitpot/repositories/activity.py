from __future__ import annotations

from typing import List

from ..db import Database
from ..models import Activity
from ..timeutil import now_iso


class ActivityRepository:
    """An append-only feed of what happened in a group, shown on the group page."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def log(self, group_id: int, kind: str, message: str) -> Activity:
        created_at = now_iso()
        activity_id = self.db.insert(
            "INSERT INTO activity (group_id, kind, message, created_at) VALUES (?, ?, ?, ?)",
            (group_id, kind, message, created_at),
        )
        return Activity(id=activity_id, group_id=group_id, kind=kind, message=message,
                        created_at=created_at)

    def recent(self, group_id: int, limit: int = 20) -> List[Activity]:
        rows = self.db.query(
            "SELECT * FROM activity WHERE group_id = ? ORDER BY id DESC LIMIT ?",
            (group_id, limit),
        )
        return [
            Activity(id=r["id"], group_id=r["group_id"], kind=r["kind"],
                     message=r["message"], created_at=r["created_at"])
            for r in rows
        ]
