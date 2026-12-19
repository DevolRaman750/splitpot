"""Who is up and who is down in a group.

A member's *net balance* is everything they paid minus their share of
everything, adjusted for settlements:

* positive -> the group owes them money
* negative -> they owe the group money

Across a whole group the net balances always add up to zero.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List

from .models import Expense, Member, Settlement
from .money import format_amount, to_plain


@dataclass
class MemberBalance:
    member_id: int
    name: str
    paid: int
    owed: int
    sent: int
    received: int

    @property
    def net(self) -> int:
        return self.paid - self.owed + self.sent - self.received

    def to_dict(self, currency: str) -> dict:
        return {
            "member_id": self.member_id,
            "name": self.name,
            "paid": to_plain(self.paid, currency),
            "share": to_plain(self.owed, currency),
            "settled_out": to_plain(self.sent, currency),
            "settled_in": to_plain(self.received, currency),
            "net": to_plain(self.net, currency),
            "net_display": format_amount(self.net, currency),
            "status": "owed" if self.net > 0 else "owes" if self.net < 0 else "settled",
        }


def compute_balances(members: Iterable[Member], expenses: Iterable[Expense],
                     settlements: Iterable[Settlement]) -> List[MemberBalance]:
    rows: Dict[int, MemberBalance] = {
        m.id: MemberBalance(member_id=m.id, name=m.name, paid=0, owed=0, sent=0, received=0)
        for m in members
    }

    def row(member_id: int) -> MemberBalance:
        # Members with history cannot be removed, but keep a placeholder rather
        # than crash if old data ever points at one that is gone.
        if member_id not in rows:
            rows[member_id] = MemberBalance(member_id, f"member {member_id}", 0, 0, 0, 0)
        return rows[member_id]

    for expense in expenses:
        row(expense.paid_by).paid += expense.amount
        for share in expense.shares:
            row(share.member_id).owed += share.amount

    for settlement in settlements:
        # Paying someone back reduces what you owe, i.e. raises your net.
        row(settlement.from_member).sent += settlement.amount
        row(settlement.to_member).received += settlement.amount

    return sorted(rows.values(), key=lambda b: b.member_id)


def net_balances(balances: Iterable[MemberBalance]) -> Dict[int, int]:
    return {b.member_id: b.net for b in balances}
