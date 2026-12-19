from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Mapping

from ..balances import MemberBalance, compute_balances
from ..errors import Conflict, ValidationError
from ..models import Group, Member
from ..money import format_amount, get_currency, to_plain
from ..validation import optional_email, require_object, require_str

if TYPE_CHECKING:  # pragma: no cover
    from .app import Splitpot


class GroupService:
    def __init__(self, app: "Splitpot") -> None:
        self.app = app

    # -- groups -----------------------------------------------------------

    def create(self, body: Any) -> Group:
        body = require_object(body)
        name = require_str(body, "name", max_len=80)
        currency = get_currency(body.get("currency") or self.app.settings.default_currency)
        member_names = body.get("members", [])
        if not isinstance(member_names, list):
            raise ValidationError("members must be a list of names", field="members")

        with self.app.db.transaction():
            group = self.app.group_repo.create(name, currency.code)
            self.app.activity_repo.log(group.id, "group.created", f"Group \u201c{name}\u201d created")
            for raw in member_names:
                self.add_member(group.id, {"name": raw})
        return group

    def rename(self, group_id: int, body: Any) -> Group:
        body = require_object(body)
        name = require_str(body, "name", max_len=80)
        group = self.app.group_repo.rename(group_id, name)
        self.app.activity_repo.log(group_id, "group.renamed", f"Group renamed to \u201c{name}\u201d")
        return group

    def delete(self, group_id: int) -> None:
        self.app.group_repo.delete(group_id)

    def detail(self, group_id: int) -> dict:
        group = self.app.group_repo.require(group_id)
        members = self.app.member_repo.list_for_group(group_id)
        total = self.app.expense_repo.total(group_id)
        return {
            **group.to_dict(),
            "members": [m.to_dict() for m in members],
            "expense_count": self.app.expense_repo.count(group_id),
            "total_spent": to_plain(total, group.currency),
            "total_spent_display": format_amount(total, group.currency),
        }

    # -- members ----------------------------------------------------------

    def add_member(self, group_id: int, body: Any) -> Member:
        self.app.group_repo.require(group_id)
        body = require_object(body)
        name = require_str(body, "name", max_len=60)
        email = optional_email(body)
        member = self.app.member_repo.create(group_id, name, email)
        self.app.activity_repo.log(group_id, "member.added", f"{name} joined the group")
        return member

    def remove_member(self, group_id: int, member_id: int) -> None:
        member = self.app.member_repo.require(group_id, member_id)
        if self.app.member_repo.has_history(member_id):
            raise Conflict(
                f"{member.name} has expenses or settlements in this group and cannot be removed"
            )
        self.app.member_repo.delete(member_id)
        self.app.activity_repo.log(group_id, "member.removed", f"{member.name} left the group")

    # -- balances ---------------------------------------------------------

    def balances(self, group_id: int) -> List[MemberBalance]:
        self.app.group_repo.require(group_id)
        return compute_balances(
            self.app.member_repo.list_for_group(group_id),
            self.app.expense_repo.list(group_id),
            self.app.settlement_repo.list_for_group(group_id),
        )

    def balances_payload(self, group_id: int) -> dict:
        group = self.app.group_repo.require(group_id)
        rows = self.balances(group_id)
        return {
            "group_id": group_id,
            "currency": group.currency,
            "balances": [b.to_dict(group.currency) for b in rows],
        }

    def recent_activity(self, group_id: int, limit: int = 20) -> List[dict]:
        self.app.group_repo.require(group_id)
        return [a.to_dict() for a in self.app.activity_repo.recent(group_id, limit)]

    def list(self) -> List[Mapping[str, Any]]:
        return [g.to_dict() for g in self.app.group_repo.list()]
