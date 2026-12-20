# SplitSmart – Expense Management System

SplitSmart is a web-based expense management application developed using Python Flask and SQLite. It helps friends, roommates and groups manage shared expenses, calculate individual balances, track transactions and settle outstanding payments through a centralized platform.

## Problem Statement

Managing shared expenses among friends or roommates can become complicated when multiple people contribute different amounts. Manually calculating individual shares and tracking outstanding payments can lead to confusion and errors.

SplitSmart addresses this problem by providing a centralized platform to record shared expenses, manage groups, calculate balances and track settlements.

## Objectives

- Simplify shared expense management.
- Provide secure user registration and login.
- Allow users to create groups and add members.
- Record and split expenses equally among selected participants.
- Automatically calculate individual balances.
- Minimize the number of transactions required to settle debts.
- Maintain expense and settlement history.
- Provide visual insights into group spending.

## Features

### 1. User Authentication
- User registration and login.
- Password hashing for secure password storage.
- Session-based authentication.
- Protected application pages.

### 2. Group Management
- Create expense groups.
- Add members using their username or email.
- View group members.
- Access group-specific expense information.
- Restrict group access to authorized members.

### 3. Expense Management
- Add expenses to groups.
- Specify the expense description, amount, category and date.
- Select the member who paid.
- Select participants among whom the expense is divided.
- Automatically split expenses equally.
- Delete expenses with appropriate permissions.

### 4. Balance Calculation
- Calculate individual net balances.
- Identify who owes money and who should receive money.
- Generate simplified payment suggestions.
- Minimize the number of transactions required to settle group debts.

### 5. Settlement Management
- Record payments between group members.
- Update balances after settlements.
- Display outstanding amounts.
- Track settlement transactions.

### 6. Transaction History
- View expenses and settlements together.
- Filter transactions by group.
- Search transactions by member.
- Filter transactions using date ranges.

### 7. Dashboard and Analytics
- Display total amounts owed and amounts to be paid.
- View group-wise balances.
- Display category-wise spending charts.
- Visualize spending by member.
- View monthly spending trends.
- Support dark and light themes.
- Provide printable group statements.

### 8. Read-only JSON API
- Retrieve group information.
- View group members and total spending.
- Access individual balances.
- Retrieve suggested payments.
- View recent expenses.
- Restrict API access to authenticated group members.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| SQLite | Database management |
| HTML5 | Frontend structure |
| CSS3 | Styling and responsive layout |
| Jinja2 | Dynamic HTML rendering |
| JavaScript | Client-side functionality |
| Chart.js | Data visualization |
| Git | Version control |
| GitHub | Collaborative development |

## Project Structure

```text
SplitSmart/
│
├── static/
│   ├── uploads/
│   └── style.css
│
├── templates/
│   ├── add_expense.html
│   ├── base.html
│   ├── dashboard.html
│   ├── group_detail.html
│   ├── history.html
│   ├── login.html
│   └── register.html
│
├── tests/
│   └── test_app.py
│
├── app.py
├── balances.py
├── db.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Database Design

SplitSmart uses SQLite to store application data.

The database contains the following tables:

| Table | Description |
|---|---|
| users | Stores user account information |
| expense_groups | Stores expense group details |
| group_members | Maintains group membership |
| expenses | Stores expense information |
| expense_splits | Stores individual expense shares |
| settlements | Records payments between members |

## Installation and Setup

### Prerequisites

- Python 3.x
- pip
- Git
- Visual Studio Code (recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/sohan-commits/SplitSmart1.git

cd SplitSmart1
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Set a secure Flask secret key using the `SECRET_KEY` environment variable.

For PowerShell:

```powershell
$env:SECRET_KEY="your_secure_secret_key"
```

### 5. Run the Application

```bash
python app.py
```

Open the application in your browser:

http://127.0.0.1:5000

The SQLite database is initialized by the application.

## Testing

The project includes automated tests using pytest.

Run the test suite:

```bash
python -m pytest -v
```

The tests cover:

- Authentication and protected routes.
- Dashboard balance calculations.
- Group access restrictions.
- Simplified payment suggestions.
- Settlement processing.
- Transaction history filters.
- JSON API responses.
- Expense deletion permissions.
- Equal-split rounding accuracy.

## Git and GitHub Collaboration

The project follows a feature-branch-based Git workflow to support collaborative development among four team members.

### Main Branch

The `main` branch contains the integrated project code.

### Git Workflow

1. Clone the shared GitHub repository.
2. Create or switch to the assigned feature branch.
3. Implement the assigned functionality.
4. Commit changes with meaningful commit messages.
5. Push the feature branch to GitHub.
6. Create a Pull Request.
7. Review changes and merge approved code into the main branch.

Example:

```bash
git checkout feature/sohan-foundation

git add .

git commit -m "feat: implement settlement and balance APIs"

git push origin feature/sohan-foundation
```

## Future Enhancements

- Custom expense splitting.
- Expense editing functionality.
- Email notifications for settlements.
- Expense reminders.
- PDF expense report downloads.
- Recurring expenses.
- Multi-currency support.

## Team Members

This project is developed collaboratively by a team of four members as part of the Software Engineering and Project Management (SEPM) course.

| Name | Role |
|---|---|
| Sohan | Team Lead – Foundation, Settlements and API |
| Tushar | Group and Expense Management |
| Nidhi | Balance Engine, Analytics and QA |
| Sharanya | Frontend and UI/UX |

## Project Information

- **Project Name:** SplitSmart – Expense Management System
- **Domain:** Web Application Development
- **Backend:** Python Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS and JavaScript
- **Testing:** Pytest
- **Course:** Software Engineering and Project Management (SEPM)
- **Department:** Artificial Intelligence and Machine Learning

---

**SplitSmart – Making shared expenses simple, transparent and hassle-free.**