"""Plain data objects passed between the storage, service and API layers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .money import format_amount, to_plain

SPLIT_METHODS = ("equal", "exact", "percent", "shares")

CATEGORIES = (
    "general",
    "food",
    "groceries",
    "rent",
    "utilities",
    "travel",
    "transport",
    "entertainment",
    "shopping",
    "health",
    "other",
)


@dataclass
class Group:
    id: int
    name: str
    currency: str
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "currency": self.currency,
            "created_at": self.created_at,
        }


@dataclass
class Member:
    id: int
    group_id: int
    name: str
    email: Optional[str]
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group_id": self.group_id,
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at,
        }


@dataclass
class Share:
    member_id: int
    amount: int


@dataclass
class Expense:
    id: int
    group_id: int
    description: str
    amount: int
    currency: str
    paid_by: int
    category: str
    split_method: str
    spent_at: str
    created_at: str
    shares: List[Share] = field(default_factory=list)

    @property
    def spent_on(self) -> str:
        """Just the date part of ``spent_at`` (``YYYY-MM-DD``)."""
        return self.spent_at[:10]

    def share_for(self, member_id: int) -> int:
        return sum(s.amount for s in self.shares if s.member_id == member_id)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group_id": self.group_id,
            "description": self.description,
            "amount": to_plain(self.amount, self.currency),
            "amount_display": format_amount(self.amount, self.currency),
            "currency": self.currency,
            "paid_by": self.paid_by,
            "category": self.category,
            "split_method": self.split_method,
            "spent_at": self.spent_at,
            "created_at": self.created_at,
            "shares": [
                {"member_id": s.member_id, "amount": to_plain(s.amount, self.currency)}
                for s in self.shares
            ],
        }


@dataclass
class Settlement:
    id: int
    group_id: int
    from_member: int
    to_member: int
    amount: int
    currency: str
    settled_at: str
    note: Optional[str]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group_id": self.group_id,
            "from_member": self.from_member,
            "to_member": self.to_member,
            "amount": to_plain(self.amount, self.currency),
            "amount_display": format_amount(self.amount, self.currency),
            "currency": self.currency,
            "settled_at": self.settled_at,
            "note": self.note,
        }


@dataclass
class Activity:
    id: int
    group_id: int
    kind: str
    message: str
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "group_id": self.group_id,
            "kind": self.kind,
            "message": self.message,
            "created_at": self.created_at,
        }
