# SplitSmart: Expense Management System

Track shared expenses with friends or roommates and see who owes whom.
SEPM project, BMSIT&M (AIML-3). Flask + SQLite.

## Features
- Register / login (hashed passwords)
- Groups, members, equal-split expenses, delete expense (creator or group owner)
- Balances, simplified payments (fewest transactions), Settle Up
- `/history`: expenses + settlements, filter by group, member and date range
- Charts (Chart.js), dark/light theme, mobile layout, printable statement
- Read-only JSON API

## Run
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```
Open http://127.0.0.1:5000

## Tests
```powershell
.\.venv\Scripts\python -m pytest -v
```

## JSON API (login required, members only)
`GET /api/groups/<id>` returns:
```json
{"id": 1, "name": "Trip", "members": ["alice", "bob"], "total_spent": 100.0,
 "balances": {"alice": 50.0, "bob": -50.0},
 "suggested_payments": [{"from": "bob", "to": "alice", "amount": 50.0}],
 "recent_expenses": [{"description": "Dinner", "amount": 100.0, "category": "Food", "expense_date": "2026-12-07"}]}
```
`GET /groups/<id>/analytics` returns `by_category`, `by_member`, `by_month` as `[label, total]` lists.

## Team
| Member | Role | Branch |
|---|---|---|
| Sohan | Foundation, Settlements & API/Docs (Lead) | `feature/sohan-foundation` |
| Tushar | Groups & Expense Workflow | `feature/tushar-expenses` |
| Nidhi | Balance Engine, Analytics & QA | `feature/nidhi-balances` |
| Sharanya | Frontend & UI/UX | `feature/sharanya-ui` |
