import pytest
from app import app
from db import init_db


@pytest.fixture
def client(tmp_path):
    app.config["DATABASE"] = str(tmp_path / "test.db")
    app.config["TESTING"] = True
    with app.app_context():
        init_db()
    return app.test_client()


def register_login(client, name="alice"):
    client.post("/register", data={"username": name, "email": f"{name}@x.com", "password": "secret123"})
    client.post("/login", data={"username": name, "password": "secret123"})


def test_dashboard_requires_login(client):
    assert client.get("/dashboard").status_code == 302


def test_register_login_dashboard(client):
    register_login(client)
    assert b"Your Dashboard" in client.get("/dashboard").data


def test_group_expense_and_balance(client):
    register_login(client, "alice")
    client.post("/register", data={"username": "bob", "email": "bob@x.com", "password": "secret123"})
    client.post("/groups/new", data={"name": "Trip"})
    client.post("/groups/1/members", data={"identifier": "bob"})
    client.post("/groups/1/expenses", data={"description": "Dinner", "amount": "100",
                "paid_by": "1", "participants": ["1", "2"]})
    page = client.get("/dashboard").data
    assert b"You are owed" in page and b"50.00" in page


def test_non_member_forbidden(client):
    register_login(client, "alice")
    client.post("/groups/new", data={"name": "Private"})
    client.get("/logout")
    register_login(client, "eve")
    assert client.get("/groups/1").status_code == 403