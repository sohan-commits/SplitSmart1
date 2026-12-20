import os, sqlite3, functools
from datetime import date
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, g, abort, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db, close_db, init_db
from balances import net_balances, simplify_debts

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-later")
app.config["DATABASE"] = os.path.join(app.root_path, "splitsmart.db")
app.teardown_appcontext(close_db)

with app.app_context():
    init_db()


@app.before_request
def load_user():
    uid = session.get("user_id")
    g.user = None
    if uid:
        g.user = get_db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **kw):
        if g.user is None:
            return redirect(url_for("login"))
        return view(*a, **kw)
    return wrapped


def get_group_or_404(group_id):
    db = get_db()
    group = db.execute("SELECT * FROM expense_groups WHERE id=?", (group_id,)).fetchone()
    if group is None:
        abort(404)
    if db.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",
                  (group_id, g.user["id"])).fetchone() is None:
        abort(403)
    return group


def member_rows(group_id):
    return get_db().execute(
        "SELECT u.id, u.username FROM users u JOIN group_members m ON m.user_id=u.id "
        "WHERE m.group_id=? ORDER BY u.username", (group_id,)).fetchall()


# ---------- auth ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if not username or not email or len(password) < 6:
            flash("Fill all fields. Password needs 6 characters.", "error")
        else:
            try:
                db = get_db()
                db.execute("INSERT INTO users (username, email, password_hash) VALUES (?,?,?)",
                           (username, email, generate_password_hash(password)))
                db.commit()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Username or email already taken.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_db().execute("SELECT * FROM users WHERE username=?",
                                (request.form["username"].strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- dashboard ----------
@app.route("/")
def home():
    return redirect(url_for("dashboard" if g.user else "login"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    rows = db.execute(
        "SELECT eg.id, eg.name FROM expense_groups eg JOIN group_members m ON m.group_id=eg.id "
        "WHERE m.user_id=? ORDER BY eg.id DESC", (g.user["id"],)).fetchall()
    cards, owed, owe = [], 0.0, 0.0
    for r in rows:
        bal = net_balances(db, r["id"]).get(g.user["id"], 0.0)
        owed += max(bal, 0)
        owe += max(-bal, 0)
        cards.append({"id": r["id"], "name": r["name"],
                      "members": [m["username"] for m in member_rows(r["id"])], "balance": bal})
    return render_template("dashboard.html", cards=cards,
                           total_owed=round(owed, 2), total_owe=round(owe, 2))


# ---------- groups ----------
@app.route("/groups/new", methods=["POST"])
@login_required
def create_group():
    name = request.form["name"].strip()
    if not name:
        flash("Group name is required.", "error")
        return redirect(url_for("dashboard"))
    db = get_db()
    cur = db.execute("INSERT INTO expense_groups (name, created_by) VALUES (?,?)", (name, g.user["id"]))
    db.execute("INSERT INTO group_members (group_id, user_id) VALUES (?,?)", (cur.lastrowid, g.user["id"]))
    db.commit()
    return redirect(url_for("group_detail", group_id=cur.lastrowid))


@app.route("/groups/<int:group_id>")
@login_required
def group_detail(group_id):
    group = get_group_or_404(group_id)
    db = get_db()
    members = member_rows(group_id)
    names = {m["id"]: m["username"] for m in members}
    expenses = db.execute(
        "SELECT e.*, u.username AS payer FROM expenses e JOIN users u ON u.id=e.paid_by "
        "WHERE e.group_id=? ORDER BY e.expense_date DESC, e.id DESC", (group_id,)).fetchall()
    net = net_balances(db, group_id)
    balances = [{"name": names.get(u, "Former member"), "amount": a} for u, a in net.items()]
    debts = [{"from": names.get(a, "?"), "to": names.get(b, "?"), "amount": x}
             for a, b, x in simplify_debts(net)]
    return render_template("group_detail.html", group=group, members=members, expenses=expenses,
                           balances=balances, debts=debts, today=date.today().isoformat(),
                           total=round(sum(e["amount"] for e in expenses), 2))


@app.route("/groups/<int:group_id>/members", methods=["POST"])
@login_required
def add_member(group_id):
    get_group_or_404(group_id)
    ident = request.form["identifier"].strip()
    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username=? OR email=?", (ident, ident.lower())).fetchone()
    if user is None:
        flash("No user found with that username or email.", "error")
    else:
        try:
            db.execute("INSERT INTO group_members (group_id, user_id) VALUES (?,?)", (group_id, user["id"]))
            db.commit()
            flash("Member added.", "success")
        except sqlite3.IntegrityError:
            flash("Already a member.", "error")
    return redirect(url_for("group_detail", group_id=group_id))

@app.route("/groups/<int:group_id>/expenses/new", methods=["GET"])
@login_required
def new_expense(group_id):
    group = get_group_or_404(group_id) 
    members = member_rows(group_id)

    return render_template(
        "add_expense.html",
        group=group,
        members=members,
        today=date.today().isoformat()
    )

@app.route("/groups/<int:group_id>/expenses", methods=["POST"])
@login_required
def add_expense(group_id):
    get_group_or_404(group_id)
    db = get_db()
    member_ids = {m["id"] for m in member_rows(group_id)}
    back = redirect(url_for("group_detail", group_id=group_id))
    try:
        amount = round(float(request.form["amount"]), 2)
        paid_by = int(request.form["paid_by"])
        participants = [int(x) for x in request.form.getlist("participants")]
    except (ValueError, KeyError):
        flash("Invalid expense details encountered.", "error")
        return back
    description = request.form["description"].strip()
    if (not description or amount <= 0 or not participants
            or paid_by not in member_ids or not set(participants) <= member_ids):
        flash("Check description, amount, payer and participants.", "error")
        return back
    cur = db.execute(
        "INSERT INTO expenses (group_id, description, amount, category, paid_by, expense_date, created_by) "
        "VALUES (?,?,?,?,?,?,?)",
        (group_id, description, amount, request.form.get("category", "General"), paid_by,
         request.form.get("expense_date") or date.today().isoformat(), g.user["id"]))
    base, rem = divmod(round(amount * 100), len(participants))
    for i, uid in enumerate(participants):
        db.execute("INSERT INTO expense_splits (expense_id, user_id, amount) VALUES (?,?,?)",
                   (cur.lastrowid, uid, (base + (1 if i < rem else 0)) / 100))
    db.commit()
    flash("Expense added.", "success")
    return back


@app.route("/groups/<int:group_id>/expenses/<int:eid>/delete", methods=["POST"])
@login_required
def delete_expense(group_id, eid):
    group = get_group_or_404(group_id)
    db = get_db()
    e = db.execute("SELECT * FROM expenses WHERE id=? AND group_id=?", (eid, group_id)).fetchone()
    if e is None:
        abort(404)
    if g.user["id"] not in (e["created_by"], group["created_by"]):
        abort(403)
    db.execute("DELETE FROM expense_splits WHERE expense_id=?", (eid,))
    db.execute("DELETE FROM expenses WHERE id=?", (eid,))
    db.commit()
    flash("Expense deleted.", "success")
    return redirect(url_for("group_detail", group_id=group_id))


@app.route("/groups/<int:group_id>/settle", methods=["POST"])
@login_required
def settle(group_id):
    get_group_or_404(group_id)
    ids = {m["id"] for m in member_rows(group_id)}
    try:
        payer, payee = int(request.form["payer_id"]), int(request.form["payee_id"])
        amount = round(float(request.form["amount"]), 2)
    except (ValueError, KeyError):
        flash("Invalid settlement.", "error")
        return redirect(url_for("group_detail", group_id=group_id))
    if payer == payee or amount <= 0 or payer not in ids or payee not in ids:
        flash("Pick two different members and a positive amount.", "error")
    else:
        db = get_db()
        db.execute("INSERT INTO settlements (group_id, payer_id, payee_id, amount, settled_on) VALUES (?,?,?,?,?)",
                   (group_id, payer, payee, amount, date.today().isoformat()))
        db.commit()
        flash("Payment recorded.", "success")
    return redirect(url_for("group_detail", group_id=group_id))


# ---------- history ----------
@app.route("/history")
@login_required
def history():
    db = get_db()
    groups = db.execute(
        "SELECT eg.id, eg.name FROM expense_groups eg JOIN group_members m ON m.group_id=eg.id "
        "WHERE m.user_id=? ORDER BY eg.name", (g.user["id"],)).fetchall()
    gid = request.args.get("group", type=int)
    member = request.args.get("member", "").strip().lower()
    start, end = request.args.get("start", ""), request.args.get("end", "")
    items = []
    for grp in groups:
        if gid and grp["id"] != gid:
            continue
        for e in db.execute("SELECT e.*, u.username AS payer FROM expenses e JOIN users u ON u.id=e.paid_by "
                            "WHERE e.group_id=?", (grp["id"],)):
            items.append({"date": e["expense_date"] or "", "type": "Expense", "group": grp["name"],
                          "text": f'{e["description"]} ({e["category"]}), paid by {e["payer"]}',
                          "amount": e["amount"], "people": [e["payer"].lower()]})
        for s in db.execute("SELECT s.*, a.username AS pn, b.username AS rn FROM settlements s "
                            "JOIN users a ON a.id=s.payer_id JOIN users b ON b.id=s.payee_id "
                            "WHERE s.group_id=?", (grp["id"],)):
            items.append({"date": s["settled_on"] or "", "type": "Settlement", "group": grp["name"],
                          "text": f'{s["pn"]} paid {s["rn"]}', "amount": s["amount"],
                          "people": [s["pn"].lower(), s["rn"].lower()]})
    if member:
        items = [i for i in items if any(member in p for p in i["people"])]
    if start:
        items = [i for i in items if i["date"] >= start]
    if end:
        items = [i for i in items if i["date"] <= end]
    items.sort(key=lambda i: i["date"], reverse=True)
    return render_template("history.html", items=items, groups=groups,
                           f={"group": gid, "member": request.args.get("member", ""), "start": start, "end": end})


# ---------- JSON ----------
@app.route("/groups/<int:group_id>/analytics")
@login_required
def analytics(group_id):
    get_group_or_404(group_id)
    db = get_db()
    def rows(sql):
        return [[r[0], round(r[1], 2)] for r in db.execute(sql, (group_id,))]
    return jsonify(
        by_category=rows("SELECT category, SUM(amount) FROM expenses WHERE group_id=? GROUP BY category"),
        by_member=rows("SELECT u.username, SUM(e.amount) FROM expenses e JOIN users u ON u.id=e.paid_by "
                       "WHERE e.group_id=? GROUP BY u.username"),
        by_month=rows("SELECT strftime('%Y-%m', expense_date), SUM(amount) FROM expenses "
                      "WHERE group_id=? GROUP BY 1 ORDER BY 1"))


@app.route("/api/groups/<int:group_id>")
@login_required
def api_group(group_id):
    group = get_group_or_404(group_id)
    db = get_db()
    members = member_rows(group_id)
    names = {m["id"]: m["username"] for m in members}
    net = net_balances(db, group_id)
    recent = db.execute("SELECT description, amount, category, expense_date FROM expenses "
                        "WHERE group_id=? ORDER BY expense_date DESC, id DESC LIMIT 10", (group_id,))
    total = db.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE group_id=?", (group_id,)).fetchone()[0]
    return jsonify(id=group["id"], name=group["name"], members=[m["username"] for m in members],
                   total_spent=round(total, 2),
                   balances={names.get(u, str(u)): a for u, a in net.items()},
                   suggested_payments=[{"from": names.get(a), "to": names.get(b), "amount": x}
                                       for a, b, x in simplify_debts(net)],
                   recent_expenses=[dict(r) for r in recent])


if __name__ == "__main__":
    app.run(debug=True)
