import unittest

from splitpot.balances import MemberBalance, compute_balances, net_balances
from splitpot.models import Expense, Member, Settlement, Share


def member(member_id, name):
    return Member(id=member_id, group_id=1, name=name, email=None, created_at="")


def expense(expense_id, paid_by, amount, shares):
    return Expense(id=expense_id, group_id=1, description="x", amount=amount, currency="USD",
                   paid_by=paid_by, category="general", split_method="exact",
                   spent_at="2026-03-01T00:00:00", created_at="",
                   shares=[Share(m, a) for m, a in shares.items()])


def settlement(from_member, to_member, amount):
    return Settlement(id=1, group_id=1, from_member=from_member, to_member=to_member,
                      amount=amount, currency="USD", settled_at="", note=None)


MEMBERS = [member(1, "Ana"), member(2, "Ben"), member(3, "Cleo")]


class BalanceTests(unittest.TestCase):
    def test_payer_is_owed_everyone_elses_share(self):
        rows = compute_balances(MEMBERS, [expense(1, 1, 9000, {1: 3000, 2: 3000, 3: 3000})], [])
        self.assertEqual(net_balances(rows), {1: 6000, 2: -3000, 3: -3000})

    def test_balances_add_up_to_zero(self):
        expenses = [
            expense(1, 1, 9000, {1: 3000, 2: 3000, 3: 3000}),
            expense(2, 2, 2500, {2: 1000, 3: 1500}),
            expense(3, 3, 1200, {1: 1200}),
        ]
        rows = compute_balances(MEMBERS, expenses, [])
        self.assertEqual(sum(r.net for r in rows), 0)

    def test_settlement_moves_money_back(self):
        rows = compute_balances(
            MEMBERS,
            [expense(1, 1, 9000, {1: 3000, 2: 3000, 3: 3000})],
            [settlement(2, 1, 3000)],
        )
        self.assertEqual(net_balances(rows), {1: 3000, 2: 0, 3: -3000})

    def test_member_without_activity_is_settled(self):
        rows = compute_balances(MEMBERS, [], [])
        self.assertTrue(all(r.net == 0 for r in rows))
        self.assertEqual([r.name for r in rows], ["Ana", "Ben", "Cleo"])

    def test_unknown_member_gets_placeholder(self):
        rows = compute_balances(MEMBERS[:1], [expense(1, 1, 500, {1: 250, 9: 250})], [])
        self.assertEqual(rows[-1].name, "member 9")
        self.assertEqual(rows[-1].net, -250)

    def test_to_dict(self):
        row = MemberBalance(member_id=1, name="Ana", paid=9000, owed=3000, sent=0, received=0)
        data = row.to_dict("USD")
        self.assertEqual(data["net"], "60.00")
        self.assertEqual(data["net_display"], "$60.00")
        self.assertEqual(data["status"], "owed")
        self.assertEqual(MemberBalance(2, "Ben", 0, 500, 0, 0).to_dict("USD")["status"], "owes")
        self.assertEqual(MemberBalance(3, "Cleo", 0, 0, 0, 0).to_dict("USD")["status"], "settled")


if __name__ == "__main__":
    unittest.main()
