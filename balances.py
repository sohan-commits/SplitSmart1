def net_balances(db, group_id):
    """{user_id: net}. Positive = is owed, negative = owes."""
    net = {}
    def add(u, a):
        net[u] = net.get(u, 0.0) + a
    for r in db.execute("SELECT user_id FROM group_members WHERE group_id=?", (group_id,)):
        add(r["user_id"], 0.0)
    for r in db.execute("SELECT paid_by, amount FROM expenses WHERE group_id=?", (group_id,)):
        add(r["paid_by"], r["amount"])
    for r in db.execute("SELECT s.user_id, s.amount FROM expense_splits s JOIN expenses e ON e.id=s.expense_id WHERE e.group_id=?", (group_id,)):
        add(r["user_id"], -r["amount"])
    for r in db.execute("SELECT payer_id, payee_id, amount FROM settlements WHERE group_id=?", (group_id,)):
        add(r["payer_id"], r["amount"])
        add(r["payee_id"], -r["amount"])
    return {u: round(v, 2) for u, v in net.items()}


def simplify_debts(net):
    """Greedy: fewest payments. Returns [(from_id, to_id, amount)]."""
    cred = sorted([[u, a] for u, a in net.items() if a > 0.005], key=lambda x: -x[1])
    debt = sorted([[u, -a] for u, a in net.items() if a < -0.005], key=lambda x: -x[1])
    out, i, j = [], 0, 0
    while i < len(debt) and j < len(cred):
        pay = round(min(debt[i][1], cred[j][1]), 2)
        out.append((debt[i][0], cred[j][0], pay))
        debt[i][1] = round(debt[i][1] - pay, 2)
        cred[j][1] = round(cred[j][1] - pay, 2)
        if debt[i][1] <= 0.005: i += 1
        if cred[j][1] <= 0.005: j += 1
    return out
