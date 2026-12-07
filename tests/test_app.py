import pytest
from app import app
from db import init_db
from balances import simplify_debts


@pytest.fixture
def client(tmp_path):
    app.config["DATABASE"] = str(tmp_path / "test.db")
    app.config["TESTING"] = True
    with app.app_context():
        init_db()
    return app.test_client()


def signup(c, name):
    c.post("/register", data={"username": name, "email": f"{name}@x.com", "password": "secret123"})


def login(c, name):
    c.get("/logout")
    c.post("/login", data={"username": name, "password": "secret123"})


@pytest.fixture
def trip(client):
    signup(client, "alice"); signup(client, "bob"); login(client, "alice")
    client.post("/groups/new", data={"name": "Trip"})
    client.post("/groups/1/members", data={"identifier": "bob"})
    client.post("/groups/1/expenses", data={"description": "Dinner", "amount": "100",
                "paid_by": "1", "participants": ["1", "2"], "category": "Food"})
    return client


def test_dashboard_requires_login(client):
    assert client.get("/dashboard").status_code == 302


def test_balance_on_dashboard(trip):
    page = trip.get("/dashboard").data
    assert b"You are owed" in page and b"50.00" in page


def test_non_member_forbidden(trip):
    signup(trip, "eve"); login(trip, "eve")
    assert trip.get("/groups/1").status_code == 403
    assert trip.get("/api/groups/1").status_code == 403
    assert trip.get("/groups/1/analytics").status_code == 403


def test_simplified_payment_shown(trip):
    assert b"pays" in trip.get("/groups/1").data


def test_settle_up_clears_balance(trip):
    trip.post("/groups/1/settle", data={"payer_id": "2", "payee_id": "1", "amount": "50"})
    assert b"settled up" in trip.get("/groups/1").data.lower()
    assert trip.get("/api/groups/1").get_json()["suggested_payments"] == []


def test_settle_rejects_same_person(trip):
    trip.post("/groups/1/settle", data={"payer_id": "1", "payee_id": "1", "amount": "5"})
    assert trip.get("/api/groups/1").get_json()["balances"]["bob"] == -50.0


def test_history_filters(trip):
    trip.post("/groups/1/settle", data={"payer_id": "2", "payee_id": "1", "amount": "20"})
    page = trip.get("/history").data
    assert b"Dinner" in page and b"bob paid alice" in page
    assert b"Dinner" not in trip.get("/history?member=bob").data
    assert b"No transactions" in trip.get("/history?start=2999-01-01").data


def test_api_group(trip):
    d = trip.get("/api/groups/1").get_json()
    assert d["total_spent"] == 100 and d["balances"] == {"alice": 50.0, "bob": -50.0}
    assert d["suggested_payments"] == [{"from": "bob", "to": "alice", "amount": 50.0}]


def test_analytics(trip):
    d = trip.get("/groups/1/analytics").get_json()
    assert d["by_category"] == [["Food", 100.0]] and d["by_member"] == [["alice", 100.0]]


def test_delete_expense_permissions(trip):
    login(trip, "bob")
    assert trip.post("/groups/1/expenses/1/delete").status_code == 403
    login(trip, "alice")
    trip.post("/groups/1/expenses/1/delete")
    assert trip.get("/api/groups/1").get_json()["total_spent"] == 0


def test_odd_split_adds_up(client):
    signup(client, "a"); signup(client, "b"); signup(client, "c"); login(client, "a")
    client.post("/groups/new", data={"name": "G"})
    for u in ("b", "c"):
        client.post("/groups/1/members", data={"identifier": u})
    client.post("/groups/1/expenses", data={"description": "x", "amount": "100",
                "paid_by": "1", "participants": ["1", "2", "3"]})
    assert round(sum(client.get("/api/groups/1").get_json()["balances"].values()), 2) == 0


def test_simplify_unit():
    assert simplify_debts({1: 0.0, 2: 0.0}) == []
    r = simplify_debts({1: 30.0, 2: 20.0, 3: -50.0})
    assert sorted(r) == [(3, 1, 30.0), (3, 2, 20.0)]
