from __future__ import annotations

from typing import TYPE_CHECKING, Any, List

from ..errors import NotFound, ValidationError
from ..models import Settlement
from ..money import format_amount, parse_amount
from ..timeutil import normalize_spent_at, now_iso
from ..validation import optional_str, require_id, require_object

if TYPE_CHECKING:  # pragma: no cover
    from .app import Splitpot


class SettlementService:
    """Records money paid back between two members outside the app."""

    def __init__(self, app: "Splitpot") -> None:
        self.app = app

    def record(self, group_id: int, body: Any) -> Settlement:
        group = self.app.group_repo.require(group_id)
        body = require_object(body)
        from_id = require_id(body, "from_member")
        to_id = require_id(body, "to_member")
        if from_id == to_id:
            raise ValidationError("a member cannot pay themselves", field="to_member")
        payer = self.app.member_repo.require(group_id, from_id)
        payee = self.app.member_repo.require(group_id, to_id)
        amount = parse_amount(body.get("amount"), group.currency)
        settled_at = normalize_spent_at(body.get("settled_at") or now_iso()[:10],
                                        field="settled_at")
        note = optional_str(body, "note", max_len=200)

        with self.app.db.transaction():
            settlement = self.app.settlement_repo.add(
                group_id=group_id,
                from_member=from_id,
                to_member=to_id,
                amount=amount,
                currency=group.currency,
                settled_at=settled_at,
                note=note,
            )
            self.app.activity_repo.log(
                group_id,
                "settlement.recorded",
                f"{payer.name} paid {payee.name} {format_amount(amount, group.currency)}",
            )
        return settlement

    def list(self, group_id: int) -> List[Settlement]:
        self.app.group_repo.require(group_id)
        return self.app.settlement_repo.list_for_group(group_id)

    def delete(self, group_id: int, settlement_id: int) -> None:
        self.app.group_repo.require(group_id)
        if not self.app.settlement_repo.delete(group_id, settlement_id):
            raise NotFound(f"settlement {settlement_id} does not exist in group {group_id}")
        self.app.activity_repo.log(group_id, "settlement.deleted",
                                   f"Settlement {settlement_id} was deleted")
