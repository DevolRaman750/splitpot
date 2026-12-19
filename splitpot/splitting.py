"""How one expense is divided between the members who share it.

Four methods are supported:

* ``equal``   - everyone in ``members`` pays the same amount
* ``exact``   - each member's amount is given explicitly
* ``percent`` - each member pays a percentage (must total 100)
* ``shares``  - weights, e.g. 2 shares for a couple and 1 for a single person
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from .errors import ValidationError
from .models import SPLIT_METHODS, Share
from .money import allocate, parse_amount


def _unique_ids(member_ids: Iterable[int]) -> List[int]:
    seen: List[int] = []
    for member_id in member_ids:
        if member_id not in seen:
            seen.append(member_id)
    if not seen:
        raise ValidationError("an expense must be split between at least one member",
                              field="split")
    return seen


def split_equal(total: int, member_ids: Sequence[int]) -> List[Share]:
    ids = _unique_ids(member_ids)
    per_person = round(total / len(ids))
    return [Share(member_id=m, amount=per_person) for m in ids]


def split_exact(total: int, amounts: Mapping[int, int]) -> List[Share]:
    if not amounts:
        raise ValidationError("exact split needs an amount for each member", field="split")
    given = sum(amounts.values())
    if given != total:
        raise ValidationError(
            f"exact amounts add up to {given} but the expense is {total} (minor units)",
            field="split",
        )
    return [Share(member_id=m, amount=a) for m, a in amounts.items()]


def split_percent(total: int, percents: Mapping[int, Decimal]) -> List[Share]:
    if not percents:
        raise ValidationError("percent split needs a percentage for each member", field="split")
    for member_id, pct in percents.items():
        if pct < 0 or pct > 100:
            raise ValidationError(
                f"percentage for member {member_id} must be between 0 and 100", field="split"
            )
    if sum(percents.values()) != Decimal(100):
        raise ValidationError(
            f"percentages must add up to 100, got {sum(percents.values())}", field="split"
        )
    ids = list(percents)
    parts = allocate(total, [percents[m] for m in ids])
    return [Share(member_id=m, amount=a) for m, a in zip(ids, parts)]


def split_shares(total: int, weights: Mapping[int, int]) -> List[Share]:
    if not weights:
        raise ValidationError("shares split needs a weight for each member", field="split")
    for member_id, weight in weights.items():
        if weight < 0:
            raise ValidationError(f"shares for member {member_id} cannot be negative",
                                  field="split")
    if sum(weights.values()) == 0:
        raise ValidationError("at least one member must have a share", field="split")
    ids = list(weights)
    parts = allocate(total, [weights[m] for m in ids])
    return [Share(member_id=m, amount=a) for m, a in zip(ids, parts)]


# -- parsing the "split" object from an API request --------------------------

def _member_id(raw: object) -> int:
    try:
        member_id = int(str(raw))
    except ValueError:
        raise ValidationError(f"{raw!r} is not a member id", field="split") from None
    if member_id <= 0:
        raise ValidationError(f"{raw!r} is not a member id", field="split")
    return member_id


def _mapping(spec: Mapping, key: str) -> Mapping:
    value = spec.get(key)
    if not isinstance(value, Mapping) or not value:
        raise ValidationError(f"split.{key} must be an object of member id -> value",
                              field="split")
    return value


def build_shares(spec: Optional[Mapping], total: int, currency: str,
                 group_member_ids: Sequence[int]) -> tuple:
    """Validate a request's ``split`` object and return ``(method, shares)``.

    ``spec`` may be omitted, which means "split equally between everyone in
    the group".
    """
    if spec is None:
        spec = {"method": "equal"}
    if not isinstance(spec, Mapping):
        raise ValidationError("split must be an object", field="split")
    method = spec.get("method", "equal")
    if method not in SPLIT_METHODS:
        raise ValidationError(
            f"split.method must be one of {', '.join(SPLIT_METHODS)}", field="split"
        )

    def check_members(ids: Iterable[int]) -> None:
        for member_id in ids:
            if member_id not in group_member_ids:
                raise ValidationError(f"member {member_id} is not in this group",
                                      field="split")

    if method == "equal":
        raw_ids = spec.get("members")
        if raw_ids is None:
            ids = list(group_member_ids)
        elif isinstance(raw_ids, list):
            ids = [_member_id(x) for x in raw_ids]
        else:
            raise ValidationError("split.members must be a list of member ids", field="split")
        check_members(ids)
        return method, split_equal(total, ids)

    if method == "exact":
        raw = _mapping(spec, "amounts")
        amounts: Dict[int, int] = {}
        for key, value in raw.items():
            amounts[_member_id(key)] = parse_amount(value, currency, field="split",
                                                    allow_zero=True)
        check_members(amounts)
        return method, split_exact(total, amounts)

    if method == "percent":
        raw = _mapping(spec, "percents")
        percents: Dict[int, Decimal] = {}
        for key, value in raw.items():
            if isinstance(value, bool):
                raise ValidationError("percentages must be numbers", field="split")
            try:
                percents[_member_id(key)] = Decimal(str(value))
            except InvalidOperation:
                raise ValidationError("percentages must be numbers", field="split") from None
        check_members(percents)
        return method, split_percent(total, percents)

    raw = _mapping(spec, "shares")
    weights: Dict[int, int] = {}
    for key, value in raw.items():
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError("shares must be whole numbers", field="split")
        weights[_member_id(key)] = value
    check_members(weights)
    return method, split_shares(total, weights)
