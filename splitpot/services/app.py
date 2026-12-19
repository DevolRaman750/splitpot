from __future__ import annotations

from ..config import Settings
from ..db import Database, open_database
from ..repositories import (
    ActivityRepository,
    ExpenseRepository,
    GroupRepository,
    MemberRepository,
    SettlementRepository,
)
from .expenses import ExpenseService
from .groups import GroupService
from .reports import ReportService
from .settlements import SettlementService


class Splitpot:
    """Wires the repositories and services together around one database."""

    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings

        self.group_repo = GroupRepository(db)
        self.member_repo = MemberRepository(db)
        self.expense_repo = ExpenseRepository(db)
        self.settlement_repo = SettlementRepository(db)
        self.activity_repo = ActivityRepository(db)

        self.groups = GroupService(self)
        self.expenses = ExpenseService(self)
        self.settlements = SettlementService(self)
        self.reports = ReportService(self)

    @classmethod
    def open(cls, settings: Settings) -> "Splitpot":
        return cls(open_database(settings.db_path), settings)

    def close(self) -> None:
        self.db.close()
