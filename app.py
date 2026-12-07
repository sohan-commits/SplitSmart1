import os
import sqlite3
import functools
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, g, abort)
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db, close_db, init_db
from balances import net_balances

app = Flask(__name__)
app.secret_key = "change-this-later"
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
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def get_group_or_404(group_id):
    db = get_db()
    group = db.execute("SELECT * FROM expense_groups WHERE id=?", (group_id,)).fetchone()
    if group is None:
        abort(404)
    member = db.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",
                        (group_id, g.user["id"])).fetchone()
    if member is None:
        abort(403)
    return group


# ---------- auth ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if not username or not email or len(password) < 6:
            flash("Fill all fields. Password needs at least 6 characters.", "error")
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
        username = request.form["username"].strip()
        user = get_db().execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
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
        "SELECT eg.id, eg.name FROM expense_groups eg "
        "JOIN group_members m ON m.group_id = eg.id WHERE m.user_id=? ORDER BY eg.id DESC",
        (g.user["id"],)).fetchall()
    cards, total_owed, total_owe = [], 0.0, 0.0
    for r in rows:
        members = db.execute(
            "SELECT u.username FROM users u JOIN group_members m ON m.user_id=u.id "
            "WHERE m.group_id=?", (r["id"],)).fetchall()
        bal = net_balances(db, r["id"]).get(g.user["id"], 0.0)
        if bal > 0:
            total_owed += bal
        else:
            total_owe += -bal
        cards.append({"id": r["id"], "name": r["name"],
                      "members": [m["username"] for m in members], "balance": bal})
    return render_template("dashboard.html", cards=cards,
                           total_owed=round(total_owed, 2), total_owe=round(total_owe, 2))


# ---------- groups ----------
@app.route("/groups/new", methods=["POST"])
@login_required
def create_group():
    name = request.form["name"].strip()
    if not name:
        flash("Group name is required.", "error")
        return redirect(url_for("dashboard"))
    db = get_db()
    cur = db.execute("INSERT INTO expense_groups (name, created_by) VALUES (?,?)",
                     (name, g.user["id"]))
    db.execute("INSERT INTO group_members (group_id, user_id) VALUES (?,?)",
               (cur.lastrowid, g.user["id"]))
    db.commit()
    return redirect(url_for("group_detail", group_id=cur.lastrowid))


@app.route("/groups/<int:group_id>")
@login_required
def group_detail(group_id):
    group = get_group_or_404(group_id)
    db = get_db()
    members = db.execute(
        "SELECT u.id, u.username FROM users u JOIN group_members m ON m.user_id=u.id "
        "WHERE m.group_id=? ORDER BY u.username", (group_id,)).fetchall()
    expenses = db.execute(
        "SELECT e.*, u.username AS payer FROM expenses e JOIN users u ON u.id=e.paid_by "
        "WHERE e.group_id=? ORDER BY e.expense_date DESC, e.id DESC", (group_id,)).fetchall()
    names = {m["id"]: m["username"] for m in members}
    balances = [{"name": names.get(uid, "Former member"), "amount": amt}
                for uid, amt in net_balances(db, group_id).items()]
    total = sum(e["amount"] for e in expenses)
    return render_template("group_detail.html", group=group, members=members,
                           expenses=expenses, balances=balances, total=round(total, 2))


@app.route("/groups/<int:group_id>/members", methods=["POST"])
@login_required
def add_member(group_id):
    get_group_or_404(group_id)
    ident = request.form["identifier"].strip()
    db = get_db()
    user = db.execute("SELECT id FROM users WHERE username=? OR email=?",
                      (ident, ident.lower())).fetchone()
    if user is None:
        flash("No user found with that username or email.", "error")
    else:
        try:
            db.execute("INSERT INTO group_members (group_id, user_id) VALUES (?,?)",
                       (group_id, user["id"]))
            db.commit()
            flash("Member added.", "success")
        except sqlite3.IntegrityError:
            flash("Already a member.", "error")
    return redirect(url_for("group_detail", group_id=group_id))


@app.route("/groups/<int:group_id>/expenses", methods=["POST"])
@login_required
def add_expense(group_id):
    get_group_or_404(group_id)
    db = get_db()
    member_ids = {r["user_id"] for r in
                  db.execute("SELECT user_id FROM group_members WHERE group_id=?", (group_id,))}
    try:
        amount = round(float(request.form["amount"]), 2)
        paid_by = int(request.form["paid_by"])
        participants = [int(x) for x in request.form.getlist("participants")]
    except (ValueError, KeyError):
        flash("Invalid expense details.", "error")
        return redirect(url_for("group_detail", group_id=group_id))
    description = request.form["description"].strip()
    if (not description or amount <= 0 or not participants
            or paid_by not in member_ids or not set(participants) <= member_ids):
        flash("Check description, amount, payer and participants.", "error")
        return redirect(url_for("group_detail", group_id=group_id))

    cur = db.execute(
        "INSERT INTO expenses (group_id, description, amount, category, paid_by, expense_date, created_by) "
        "VALUES (?,?,?,?,?,?,?)",
        (group_id, description, amount, request.form.get("category", "General"), paid_by,
         request.form.get("expense_date") or None, g.user["id"]))
    cents = round(amount * 100)
    base, rem = divmod(cents, len(participants))
    for i, uid in enumerate(participants):
        share = (base + (1 if i < rem else 0)) / 100
        db.execute("INSERT INTO expense_splits (expense_id, user_id, amount) VALUES (?,?,?)",
                   (cur.lastrowid, uid, share))
    db.commit()
    flash("Expense added.", "success")
    return redirect(url_for("group_detail", group_id=group_id))


if __name__ == "__main__":
    app.run(debug=True)