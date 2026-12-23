# SpendFlow — Expense Tracker Web Application

A clean, modern, and beginner-friendly **Expense Tracker** web application built with **Python Flask**, **SQLite**, **HTML5/CSS3/JavaScript**, **Chart.js**, and **Docker** for a college placement-training mini project.

---

## Features

- **Financial Dashboard**
  - KPI summary cards: Total Expenses, Current Month Expenses (with month-over-month comparison), Total Transactions, and Highest Spending Category
  - Interactive **Monthly Budget** progress bar (green when on track, red when exceeded) with instant edit modal
  - **Monthly Spending Bar Chart** (last 6 months, powered by Chart.js)
  - **Category-wise Doughnut Chart** with Month / All-Time toggle and custom legend
  - Recent Transactions section with quick edit/delete actions
- **Add Expense (`/add`)**
  - Title, Amount in Indian Rupees (`₹`), Category picker, Date, Payment Method (`UPI`, `Cash`, `Debit Card`, `Credit Card`, `Bank Transfer`), and optional Notes
  - Live transaction preview card that updates as you type
  - Client-side and server-side validation (e.g., amount must be greater than `₹0`)
- **View Transactions (`/transactions`)**
  - Search by title, notes, or payment method
  - Filter by category and date range (`From` / `To`)
  - Sort by date or amount (ascending / descending)
  - One-click **Export CSV** for the filtered transactions
- **Edit & Delete**
  - Edit any transaction via a sleek modal directly from the Dashboard or Transactions table (also supports `/edit/<id>`)
  - Safe delete with confirmation modal (`POST` request)
- **Responsive Modern UI**
  - Dark navy sidebar with light main workspace
  - Green (`#10b981`) for positive indicators, Red (`#ef4444`) for expenses
  - Works smoothly across desktop, tablet, and mobile screens

> **First Run:** When the database is empty, the app automatically seeds realistic sample expenses (in ₹) spanning the last 6 months so the dashboard and charts look complete right away. You can edit or delete any sample transaction at any time.

---

## Project Structure

```text
Expense Tracker/
├── app.py                  # Flask routes, validation, INR formatting & CSV export
├── database.py             # SQLite setup, schema creation & first-run sample data
├── requirements.txt        # Python dependency list (Flask)
├── Dockerfile              # Docker container build instructions
├── .dockerignore           # Files excluded from Docker image
├── .gitignore              # Files excluded from Git
├── data/                   # Auto-created folder storing expenses.db
├── static/
│   ├── css/
│   │   └── style.css       # Responsive fintech design system
│   └── js/
│       └── app.js          # Charts, modals, toasts, live preview & validation
└── templates/
    ├── base.html           # Shared sidebar, topbar, modals & toast layout
    ├── dashboard.html      # KPI cards, budget tracker, charts & recent rows
    ├── transactions.html   # Full searchable/filterable transactions table
    └── add_expense.html    # Add / Edit Expense form with live preview
```

---

## Quick Start (Local Python)

1. **Create and activate a virtual environment** (recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(On macOS/Linux: `source .venv/bin/activate`)*

2. **Install Flask:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Run the application:**
   ```powershell
   python app.py
   ```

4. **Open in your browser:**
   Visit `http://localhost:5000`

---

## Run with Docker

1. **Build the Docker image:**
   ```powershell
   docker build -t spendflow-expense-tracker .
   ```

2. **Run the container (with SQLite volume persistence):**
   ```powershell
   docker run -d -p 5000:5000 -v "${PWD}/data:/app/data" --name expense-tracker spendflow-expense-tracker
   ```
   *(On macOS/Linux: replace `${PWD}` with `$(pwd)`)*

3. **Open:** `http://localhost:5000`

4. **Useful Docker commands:**
   ```powershell
   docker logs expense-tracker        # View app logs
   docker stop expense-tracker        # Stop container
   docker start expense-tracker       # Start again
   docker rm -f expense-tracker       # Remove container
   ```

---

## Git & GitHub Workflow

```powershell
git init
git add .
git commit -m "Initial commit: SpendFlow Expense Tracker web app"
git branch -M main
git remote add origin https://github.com/<your-username>/expense-tracker.git
git push -u origin main
```

*(Note: `data/*.db` and `.venv/` are already listed in `.gitignore` so local database files and virtual environments won't be pushed.)*

---

## Tech Stack

- **Backend:** Python 3.11 + Flask 3.1
- **Database:** SQLite 3 (via Python's built-in `sqlite3`)
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Charts & Icons:** Chart.js 4, Lucide Icons, Inter Font (Google Fonts)
- **Containerization:** Docker
- **Version Control:** Git & GitHub

---

## Key Security & Code Quality Practices

- **Parameterized SQL queries (`?`)** everywhere to prevent SQL injection
- **Dual validation** (instant client-side JS checks + strict server-side Flask validation)
- **POST-only destructive actions** (`/delete/<id>`, `/budget`)
- **Jinja2 auto-escaping** to prevent XSS
- **CSV formula sanitization** in `/export`
- **Safe internal redirects** on edit/delete flows
