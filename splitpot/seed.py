"""Demo data so the web page has something to show on first run."""

from __future__ import annotations

from typing import Dict, List, Tuple

from .services import Splitpot
from .timeutil import month_bounds

# (day, description, amount, payer, category)
_FLAT_MONTHLY: List[Tuple[int, str, str, str, str]] = [
    (1, "Rent", "1950.00", "Maya", "rent"),
    (4, "Groceries - weekly shop", "47.20", "Jonas", "groceries"),
    (9, "Cleaning supplies", "18.45", "Priya", "shopping"),
    (12, "Groceries - weekly shop", "63.85", "Maya", "groceries"),
    (15, "Internet", "39.99", "Priya", "utilities"),
    (19, "Pizza night", "42.40", "Jonas", "food"),
    (23, "Groceries - weekly shop", "58.20", "Priya", "groceries"),
]

_ELECTRICITY = {1: "87.40", 2: "92.15", 3: "78.90"}


def seed(sp: Splitpot, reset: bool = False) -> Dict[str, int]:
    """Create three demo groups. Returns ``{group name: group id}``."""
    if sp.group_repo.list():
        if not reset:
            raise RuntimeError("the database already has groups; use --reset to replace them")
        for group in sp.group_repo.list():
            sp.group_repo.delete(group.id)

    created: Dict[str, int] = {}

    # A shared flat: lots of small, regular expenses split three ways.
    flat = sp.groups.create({"name": "Flat 4B", "currency": "EUR",
                             "members": ["Maya", "Jonas", "Priya"]})
    created[flat.name] = flat.id
    ids = {m.name: m.id for m in sp.member_repo.list_for_group(flat.id)}
    for month in (1, 2, 3):
        for day, description, amount, payer, category in _FLAT_MONTHLY:
            sp.expenses.add(flat.id, {
                "description": description,
                "amount": amount,
                "paid_by": ids[payer],
                "category": category,
                "spent_at": f"2026-{month:02d}-{day:02d}T19:00",
            })
        last = month_bounds(2026, month)[1].day
        sp.expenses.add(flat.id, {
            "description": "Electricity bill",
            "amount": _ELECTRICITY[month],
            "paid_by": ids["Jonas"],
            "category": "utilities",
            "spent_at": f"2026-{month:02d}-{last:02d}T09:30",
        })
    sp.expenses.add(flat.id, {
        "description": "New sofa (Maya keeps it when we move out)",
        "amount": "420.00",
        "paid_by": ids["Maya"],
        "category": "shopping",
        "spent_at": "2026-02-14",
        "split": {"method": "percent",
                  "percents": {ids["Maya"]: 50, ids["Jonas"]: 25, ids["Priya"]: 25}},
    })
    sp.expenses.add(flat.id, {
        "description": "Concert tickets",
        "amount": "135.00",
        "paid_by": ids["Priya"],
        "category": "entertainment",
        "spent_at": "2026-03-20T21:00",
        "split": {"method": "equal", "members": [ids["Priya"], ids["Jonas"]]},
    })
    sp.settlements.record(flat.id, {
        "from_member": ids["Priya"], "to_member": ids["Maya"],
        "amount": "300.00", "settled_at": "2026-02-02", "note": "Bank transfer",
    })

    # A trip with mixed split methods.
    trip = sp.groups.create({"name": "Goa Trip 2026", "currency": "INR",
                             "members": ["Asha", "Ben", "Chen", "Dev"]})
    created[trip.name] = trip.id
    t = {m.name: m.id for m in sp.member_repo.list_for_group(trip.id)}
    trip_expenses = [
        ("Beach villa (3 nights)", "36000.00", "Asha", "travel", "2026-04-10",
         {"method": "shares", "shares": {t["Asha"]: 2, t["Ben"]: 2, t["Chen"]: 1, t["Dev"]: 1}}),
        ("Airport taxi", "1850.00", "Ben", "transport", "2026-04-10T14:20", None),
        ("Seafood dinner", "6420.00", "Chen", "food", "2026-04-10T21:15", None),
        ("Scooter rental", "2400.00", "Dev", "transport", "2026-04-11", None),
        ("Snorkelling trip", "7500.00", "Asha", "entertainment", "2026-04-11T09:00",
         {"method": "exact", "amounts": {t["Asha"]: "2500.00", t["Ben"]: "2500.00",
                                          t["Dev"]: "2500.00"}}),
        ("Market shopping", "3275.50", "Ben", "shopping", "2026-04-12T17:40",
         {"method": "percent", "percents": {t["Ben"]: 60, t["Chen"]: 40}}),
        ("Farewell lunch", "4100.00", "Dev", "food", "2026-04-13T13:00", None),
    ]
    for description, amount, payer, category, when, split in trip_expenses:
        body = {"description": description, "amount": amount, "paid_by": t[payer],
                "category": category, "spent_at": when}
        if split is not None:
            body["split"] = split
        sp.expenses.add(trip.id, body)

    # A small, fully settled group.
    ski = sp.groups.create({"name": "Ski weekend", "currency": "USD",
                            "members": ["Sam", "Alex"]})
    created[ski.name] = ski.id
    s = {m.name: m.id for m in sp.member_repo.list_for_group(ski.id)}
    sp.expenses.add(ski.id, {"description": "Lift passes", "amount": "240.00",
                             "paid_by": s["Sam"], "category": "entertainment",
                             "spent_at": "2026-01-24"})
    sp.settlements.record(ski.id, {"from_member": s["Alex"], "to_member": s["Sam"],
                                   "amount": "120.00", "settled_at": "2026-01-30"})
    return created
