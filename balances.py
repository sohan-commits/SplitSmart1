def net_balances(db, group_id):
    """Return {user_id: net}. Positive = is owed money, negative = owes money."""
    net = {}

    def add(uid, amt):
        net[uid] = net.get(uid, 0.0) + amt

    for r in db.execute("SELECT user_id FROM group_members WHERE group_id=?", (group_id,)):
        add(r["user_id"], 0.0)
    for r in db.execute("SELECT paid_by, amount FROM expenses WHERE group_id=?", (group_id,)):
        add(r["paid_by"], r["amount"])
    for r in db.execute(
        "SELECT s.user_id, s.amount FROM expense_splits s "
        "JOIN expenses e ON e.id = s.expense_id WHERE e.group_id=?", (group_id,)):
        add(r["user_id"], -r["amount"])
    for r in db.execute("SELECT payer_id, payee_id, amount FROM settlements WHERE group_id=?", (group_id,)):
        add(r["payer_id"], r["amount"])
        add(r["payee_id"], -r["amount"])
    return {uid: round(v, 2) for uid, v in net.items()}