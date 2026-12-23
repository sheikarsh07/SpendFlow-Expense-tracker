"""
Database helper module for the Expense Tracker application.
Uses Python's built-in sqlite3 module so no external database server is needed.
"""

import os
import sqlite3
from datetime import date, timedelta

# Store the SQLite database inside a dedicated data/ folder
# (This also makes persisting data with Docker volumes very easy.)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.environ.get("EXPENSE_DB_PATH", os.path.join(DATA_DIR, "expenses.db"))

# Allowed values shared across database seeding, validation, and templates
CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Education",
    "Entertainment",
    "Health",
    "Bills",
    "Others",
]

PAYMENT_METHODS = [
    "UPI",
    "Cash",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
]

DEFAULT_MONTHLY_BUDGET = 25000.0


def get_db_connection():
    """Open a connection to SQLite and return rows as dictionary-like objects."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist and seed sample data on first run."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
        """
    )

    # Set a default monthly budget if one has not been saved yet
    cursor.execute(
        "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
        ("monthly_budget", str(DEFAULT_MONTHLY_BUDGET)),
    )

    # Seed realistic sample data ONLY when the database is completely empty
    existing_count = cursor.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
    if existing_count == 0:
        sample_expenses = _build_sample_expenses()
        cursor.executemany(
            """
            INSERT INTO expenses (title, amount, category, date, payment_method, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            sample_expenses,
        )

    conn.commit()
    conn.close()


def _months_ago(base_date, months_back, day):
    """Return an ISO date string safely shifted back by N calendar months."""
    year = base_date.year
    month = base_date.month - months_back
    while month <= 0:
        month += 12
        year -= 1
    # Clamp day to valid range for the target month (e.g. Feb 28)
    if month == 12:
        next_month_first = date(year + 1, 1, 1)
    else:
        next_month_first = date(year, month + 1, 1)
    last_day = (next_month_first - timedelta(days=1)).day
    safe_day = min(day, last_day)
    return date(year, month, safe_day).isoformat()


def _build_sample_expenses():
    """
    Generate realistic sample expenses (in INR) across the last 6 months
    relative to today so the dashboard and charts look great on first launch.
    """
    today = date.today()
    current_day = today.day

    def cur_day(preferred):
        return _months_ago(today, 0, min(preferred, current_day))

    return [
        # Current month expenses
        ("College Canteen Lunch", 180.00, "Food", cur_day(2), "UPI", "Veg thali and lime soda with friends"),
        ("Metro Card Recharge", 500.00, "Transport", cur_day(3), "UPI", "Monthly metro commute pass"),
        ("Data Structures & Algorithms Book", 850.00, "Education", cur_day(5), "Debit Card", "Placement interview prep textbook"),
        ("Mobile Recharge (5G Plan)", 349.00, "Bills", cur_day(6), "UPI", "28-day unlimited data plan"),
        ("Swiggy Dinner Order", 420.00, "Food", cur_day(8), "UPI", "Paneer butter masala and naan"),
        ("Movie Ticket - PVR Cinemas", 380.00, "Entertainment", cur_day(10), "Credit Card", "Weekend movie with college group"),
        ("Hostel Electricity Bill", 1250.00, "Bills", cur_day(11), "Bank Transfer", "Shared room electricity charges"),
        ("Pharmacy & Vitamins", 465.00, "Health", cur_day(12), "Cash", "Multivitamins and first-aid items"),
        ("Formal Shirt for Placements", 1899.00, "Shopping", cur_day(14), "Credit Card", "Mock interview attire"),
        ("Coffee & Snacks", 240.00, "Food", cur_day(15), "Cash", "Group study session at cafe"),
        ("Udemy Flask Course", 599.00, "Education", cur_day(16), "Debit Card", "Web development mini-project course"),
        ("Auto & Cab Rides", 310.00, "Transport", cur_day(18), "UPI", "Travel to seminar venue"),
        ("Broadband Wi-Fi Share", 799.00, "Bills", cur_day(19), "UPI", "Monthly hostel fiber internet"),
        ("Gym Membership Fee", 1200.00, "Health", cur_day(20), "UPI", "Monthly fitness center subscription"),
        ("Grocery & Fruits", 680.00, "Food", cur_day(21), "Debit Card", "Weekly essentials"),

        # 1 month ago
        ("Monthly Hostel Mess Fee", 4500.00, "Food", _months_ago(today, 1, 3), "Bank Transfer", "Monthly mess charges"),
        ("Train Ticket Home", 960.00, "Transport", _months_ago(today, 1, 7), "UPI", "Round-trip sleeper ticket"),
        ("Running Shoes", 2799.00, "Shopping", _months_ago(today, 1, 12), "Credit Card", "Sports sale discount"),
        ("Electricity & Water Bill", 1180.00, "Bills", _months_ago(today, 1, 15), "UPI", "Monthly utility bill"),
        ("Exam Registration Fee", 1500.00, "Education", _months_ago(today, 1, 19), "Debit Card", "Semester exam form"),
        ("Spotify & Streaming Plan", 299.00, "Entertainment", _months_ago(today, 1, 22), "UPI", "Student subscription"),
        ("Dental Checkup", 800.00, "Health", _months_ago(today, 1, 25), "Cash", "Routine scaling and checkup"),

        # 2 months ago
        ("Monthly Hostel Mess Fee", 4500.00, "Food", _months_ago(today, 2, 2), "Bank Transfer", "Monthly mess charges"),
        ("Wireless Earbuds", 2299.00, "Shopping", _months_ago(today, 2, 8), "Credit Card", "For online lectures"),
        ("City Bus Pass", 450.00, "Transport", _months_ago(today, 2, 10), "Cash", "Monthly student pass"),
        ("Laptop Cooling Pad", 950.00, "Others", _months_ago(today, 2, 14), "Debit Card", "Accessory for coding"),
        ("Electricity Bill", 1320.00, "Bills", _months_ago(today, 2, 18), "UPI", "Monthly utility bill"),
        ("Concert Entry Ticket", 1200.00, "Entertainment", _months_ago(today, 2, 23), "UPI", "College cultural fest"),

        # 3 months ago
        ("Monthly Hostel Mess Fee", 4200.00, "Food", _months_ago(today, 3, 4), "Bank Transfer", "Monthly mess charges"),
        ("Python Reference Books", 1350.00, "Education", _months_ago(today, 3, 9), "Debit Card", "Two reference guides"),
        ("Health Checkup & Blood Test", 1450.00, "Health", _months_ago(today, 3, 14), "Credit Card", "Annual student checkup"),
        ("Electricity & Wi-Fi Bill", 1890.00, "Bills", _months_ago(today, 3, 17), "UPI", "Combined monthly bill"),
        ("Cab to Railway Station", 380.00, "Transport", _months_ago(today, 3, 21), "UPI", "Early morning ride"),
        ("Backpack Upgrade", 1650.00, "Shopping", _months_ago(today, 3, 24), "Debit Card", "Water-resistant laptop bag"),

        # 4 months ago
        ("Monthly Hostel Mess Fee", 4200.00, "Food", _months_ago(today, 4, 3), "Bank Transfer", "Monthly mess charges"),
        ("Workshop Certificate Fee", 1100.00, "Education", _months_ago(today, 4, 11), "UPI", "Weekend cloud workshop"),
        ("Mobile & Internet Bills", 1148.00, "Bills", _months_ago(today, 4, 16), "UPI", "Prepaid and Wi-Fi"),
        ("Movie & Dinner Outing", 920.00, "Entertainment", _months_ago(today, 4, 20), "Cash", "Birthday celebration"),
        ("Haircut & Grooming", 450.00, "Others", _months_ago(today, 4, 25), "Cash", "Monthly personal care"),

        # 5 months ago
        ("Monthly Hostel Mess Fee", 4200.00, "Food", _months_ago(today, 5, 2), "Bank Transfer", "Monthly mess charges"),
        ("College Stationery & Printouts", 640.00, "Education", _months_ago(today, 5, 6), "Cash", "Lab manuals and notes"),
        ("Jeans & T-Shirts", 2450.00, "Shopping", _months_ago(today, 5, 13), "Credit Card", "Casual wear"),
        ("Fuel & Commute", 780.00, "Transport", _months_ago(today, 5, 17), "UPI", "Two-wheeler petrol"),
        ("Electricity Bill", 1120.00, "Bills", _months_ago(today, 5, 22), "UPI", "Monthly utility bill"),
        ("Gift for Friend", 750.00, "Others", _months_ago(today, 5, 27), "UPI", "Farewell gift"),
    ]
