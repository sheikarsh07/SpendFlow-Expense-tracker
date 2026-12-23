"""
Expense Tracker Web Application
Backend built with Python Flask and SQLite.

Features:
- Dashboard with KPI summary cards, monthly budget tracker, and Chart.js visualizations
- Add, Edit, and Delete expenses with client-side & server-side validation
- Search, category filter, date range filter, and sorting
- CSV export for filtered transactions
"""

import csv
import io
import math
from datetime import date, datetime

from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from database import (
    CATEGORIES,
    DEFAULT_MONTHLY_BUDGET,
    PAYMENT_METHODS,
    get_db_connection,
    init_db,
)

app = Flask(__name__)
import os

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "development-only-change-this"
)
# Color and icon metadata used consistently across templates and charts
CATEGORY_META = {
    "Food": {"color": "#f97316", "bg": "#fff7ed", "text": "#c2410c", "icon": "utensils"},
    "Transport": {"color": "#0ea5e9", "bg": "#f0f9ff", "text": "#0369a1", "icon": "car"},
    "Shopping": {"color": "#a855f7", "bg": "#faf5ff", "text": "#7e22ce", "icon": "shopping-bag"},
    "Education": {"color": "#6366f1", "bg": "#eef2ff", "text": "#4338ca", "icon": "graduation-cap"},
    "Entertainment": {"color": "#ec4899", "bg": "#fdf2f8", "text": "#be185d", "icon": "clapperboard"},
    "Health": {"color": "#10b981", "bg": "#ecfdf5", "text": "#047857", "icon": "heart-pulse"},
    "Bills": {"color": "#06b6d4", "bg": "#ecfeff", "text": "#0e7490", "icon": "receipt"},
    "Others": {"color": "#64748b", "bg": "#f1f5f9", "text": "#334155", "icon": "tag"},
}

PAYMENT_ICONS = {
    "UPI": "smartphone",
    "Cash": "banknote",
    "Debit Card": "credit-card",
    "Credit Card": "wallet-cards",
    "Bank Transfer": "landmark",
}

# Initialize SQLite tables and seed sample data on startup
init_db()


# ---------------------------------------------------------------------------
# Helper functions & Jinja template filters
# ---------------------------------------------------------------------------

def format_inr(value):
    """Format a number in the Indian numbering system (e.g., ₹1,25,450.00)."""
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        amount = 0.0

    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    whole, decimal = f"{amount:.2f}".split(".")

    if len(whole) > 3:
        last_three = whole[-3:]
        remaining = whole[:-3]
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        whole_formatted = ",".join(groups) + "," + last_three
    else:
        whole_formatted = whole

    # Hide ".00" when the value is an exact whole rupee amount
    if decimal == "00":
        return f"{sign}₹{whole_formatted}"
    return f"{sign}₹{whole_formatted}.{decimal}"


def format_date_display(iso_date):
    """Convert 'YYYY-MM-DD' into a readable date like '23 Dec 2026'."""
    try:
        parsed = datetime.strptime(iso_date, "%Y-%m-%d")
        return parsed.strftime("%d %b %Y")
    except (TypeError, ValueError):
        return iso_date


app.jinja_env.filters["inr"] = format_inr
app.jinja_env.filters["pretty_date"] = format_date_display


@app.context_processor
def inject_globals():
    """Make shared constants available to every HTML template."""
    return {
        "CATEGORIES": CATEGORIES,
        "PAYMENT_METHODS": PAYMENT_METHODS,
        "CATEGORY_META": CATEGORY_META,
        "PAYMENT_ICONS": PAYMENT_ICONS,
        "TODAY": date.today().isoformat(),
    }


def get_monthly_budget(conn):
    """Read the saved monthly budget from SQLite settings table."""
    row = conn.execute(
        "SELECT value FROM settings WHERE key = 'monthly_budget'"
    ).fetchone()
    try:
        budget = float(row["value"]) if row else DEFAULT_MONTHLY_BUDGET
        return budget if budget > 0 else DEFAULT_MONTHLY_BUDGET
    except (TypeError, ValueError):
        return DEFAULT_MONTHLY_BUDGET


def validate_expense_form(form):
    """
    Validate Add/Edit expense form fields on the server.
    Returns (cleaned_data_dict, list_of_error_messages).
    """
    title = form.get("title", "").strip()
    amount_raw = form.get("amount", "").strip()
    category = form.get("category", "").strip()
    expense_date = form.get("date", "").strip()
    payment_method = form.get("payment_method", "").strip()
    notes = form.get("notes", "").strip()

    errors = []

    if not title:
        errors.append("Expense title is required.")
    elif len(title) < 2 or len(title) > 100:
        errors.append("Expense title must be between 2 and 100 characters.")

    amount = None
    if not amount_raw:
        errors.append("Amount is required.")
    else:
        try:
            amount = round(float(amount_raw), 2)
            if not math.isfinite(amount) or amount <= 0:
                errors.append("Amount must be greater than ₹0.")
            elif amount > 100_000_000:
                errors.append("Amount cannot exceed ₹10,00,00,000.")
        except ValueError:
            errors.append("Please enter a valid numeric amount.")

    if category not in CATEGORIES:
        errors.append("Please select a valid category.")

    if not expense_date:
        errors.append("Date is required.")
    else:
        try:
            datetime.strptime(expense_date, "%Y-%m-%d")
        except ValueError:
            errors.append("Please enter a valid date (YYYY-MM-DD).")

    if payment_method not in PAYMENT_METHODS:
        errors.append("Please select a valid payment method.")

    if len(notes) > 300:
        errors.append("Notes cannot exceed 300 characters.")

    cleaned = {
        "title": title,
        "amount": amount_raw if amount is None else amount,
        "category": category,
        "date": expense_date,
        "payment_method": payment_method,
        "notes": notes,
    }
    return cleaned, errors


def build_filtered_query(args):
    """Build a parameterized SQL WHERE clause and ORDER BY from query params."""
    search = args.get("q", "").strip()
    category = args.get("category", "").strip()
    start_date = args.get("start_date", "").strip()
    end_date = args.get("end_date", "").strip()
    sort_by = args.get("sort", "date_desc").strip()

    conditions = []
    params = []

    if search:
        conditions.append("(title LIKE ? OR notes LIKE ? OR payment_method LIKE ?)")
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    if category and category in CATEGORIES:
        conditions.append("category = ?")
        params.append(category)

    if start_date:
        conditions.append("date >= ?")
        params.append(start_date)

    if end_date:
        conditions.append("date <= ?")
        params.append(end_date)

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    sort_options = {
        "date_desc": "date DESC, id DESC",
        "date_asc": "date ASC, id ASC",
        "amount_desc": "amount DESC, date DESC",
        "amount_asc": "amount ASC, date DESC",
    }
    order_sql = sort_options.get(sort_by, sort_options["date_desc"])
    if sort_by not in sort_options:
        sort_by = "date_desc"

    filters = {
        "q": search,
        "category": category if category in CATEGORIES else "",
        "start_date": start_date,
        "end_date": end_date,
        "sort": sort_by,
    }
    return where_sql, params, order_sql, filters


def get_last_six_month_keys():
    """Return a list of (YYYY-MM, 'Mon YYYY') tuples for the last 6 months."""
    today = date.today()
    months = []
    for offset in range(5, -1, -1):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        key = f"{year:04d}-{month:02d}"
        label = date(year, month, 1).strftime("%b %Y")
        months.append((key, label))
    return months


def compute_chart_data(conn, scope="month"):
    """Compute category breakdown and 6-month trend data for Chart.js."""
    current_month = date.today().strftime("%Y-%m")

    if scope == "month":
        cat_rows = conn.execute(
            """
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM expenses
            WHERE substr(date, 1, 7) = ?
            GROUP BY category
            ORDER BY total DESC
            """,
            (current_month,),
        ).fetchall()
    else:
        cat_rows = conn.execute(
            """
            SELECT category, ROUND(SUM(amount), 2) AS total
            FROM expenses
            GROUP BY category
            ORDER BY total DESC
            """
        ).fetchall()

    category_labels = [row["category"] for row in cat_rows]
    category_values = [float(row["total"]) for row in cat_rows]
    category_colors = [CATEGORY_META.get(cat, CATEGORY_META["Others"])["color"] for cat in category_labels]

    # Monthly trend for last 6 months
    month_pairs = get_last_six_month_keys()
    earliest_month = month_pairs[0][0]
    month_rows = conn.execute(
        """
        SELECT substr(date, 1, 7) AS ym, ROUND(SUM(amount), 2) AS total
        FROM expenses
        WHERE substr(date, 1, 7) >= ?
        GROUP BY ym
        """,
        (earliest_month,),
    ).fetchall()
    month_totals_map = {row["ym"]: float(row["total"]) for row in month_rows}

    monthly_labels = [label for _, label in month_pairs]
    monthly_keys = [key for key, _ in month_pairs]
    monthly_values = [month_totals_map.get(key, 0.0) for key in monthly_keys]

    return {
        "scope": scope,
        "categories": {
            "labels": category_labels,
            "values": category_values,
            "colors": category_colors,
            "total": round(sum(category_values), 2),
        },
        "monthly": {
            "labels": monthly_labels,
            "keys": monthly_keys,
            "values": monthly_values,
            "current_month_key": current_month,
        },
    }


def _safe_csv_cell(value):
    """Prevent spreadsheet formula injection when exporting text fields to CSV."""
    text = str(value or "")
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def dashboard():
    """Render the main dashboard with KPI cards, budget indicator, charts, and recent rows."""
    conn = get_db_connection()
    today = date.today()
    current_month = today.strftime("%Y-%m")
    current_month_label = today.strftime("%B %Y")

    # Previous month key for month-over-month comparison badge
    prev_year, prev_month = today.year, today.month - 1
    if prev_month == 0:
        prev_month = 12
        prev_year -= 1
    previous_month = f"{prev_year:04d}-{prev_month:02d}"

    total_row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count FROM expenses"
    ).fetchone()
    total_expenses = float(total_row["total"])
    total_transactions = int(total_row["count"])

    month_row = conn.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
        FROM expenses
        WHERE substr(date, 1, 7) = ?
        """,
        (current_month,),
    ).fetchone()
    month_expenses = float(month_row["total"])
    month_count = int(month_row["count"])

    prev_month_total = float(
        conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE substr(date, 1, 7) = ?",
            (previous_month,),
        ).fetchone()[0]
    )

    # Calculate percentage change compared to last month
    if prev_month_total > 0:
        mom_change_pct = round(((month_expenses - prev_month_total) / prev_month_total) * 100, 1)
    else:
        mom_change_pct = None

    # Highest spending category (overall, and fallback gracefully if empty)
    top_cat_row = conn.execute(
        """
        SELECT category, ROUND(SUM(amount), 2) AS total
        FROM expenses
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
        """
    ).fetchone()
    top_category = (
        {
            "name": top_cat_row["category"],
            "total": float(top_cat_row["total"]),
            "share": round((float(top_cat_row["total"]) / total_expenses) * 100, 1)
            if total_expenses > 0
            else 0,
        }
        if top_cat_row
        else {"name": "None", "total": 0.0, "share": 0}
    )

    # Monthly budget progress
    monthly_budget = get_monthly_budget(conn)
    budget_remaining = round(monthly_budget - month_expenses, 2)
    budget_pct = min(round((month_expenses / monthly_budget) * 100, 1), 100) if monthly_budget > 0 else 0
    budget_raw_pct = round((month_expenses / monthly_budget) * 100, 1) if monthly_budget > 0 else 0

    recent_transactions = conn.execute(
        "SELECT * FROM expenses ORDER BY date DESC, id DESC LIMIT 6"
    ).fetchall()

    chart_data = compute_chart_data(conn, scope="month")
    conn.close()

    return render_template(
        "dashboard.html",
        active_page="dashboard",
        total_expenses=total_expenses,
        month_expenses=month_expenses,
        month_count=month_count,
        current_month_label=current_month_label,
        mom_change_pct=mom_change_pct,
        total_transactions=total_transactions,
        top_category=top_category,
        monthly_budget=monthly_budget,
        budget_remaining=budget_remaining,
        budget_pct=budget_pct,
        budget_raw_pct=budget_raw_pct,
        recent_transactions=recent_transactions,
        chart_data=chart_data,
    )


@app.route("/api/dashboard-charts")
def api_dashboard_charts():
    """Return chart JSON data; allows toggling doughnut scope between 'month' and 'all'."""
    scope = request.args.get("scope", "month")
    if scope not in ("month", "all"):
        scope = "month"
    conn = get_db_connection()
    data = compute_chart_data(conn, scope=scope)
    conn.close()
    return jsonify(data)


@app.route("/transactions")
def transactions():
    """Display all expenses with search, category filter, date range filter, and sorting."""
    where_sql, params, order_sql, filters = build_filtered_query(request.args)

    conn = get_db_connection()
    rows = conn.execute(
        f"SELECT * FROM expenses {where_sql} ORDER BY {order_sql}",
        params,
    ).fetchall()
    conn.close()

    filtered_total = sum(float(row["amount"]) for row in rows)
    has_filters = any(
        [filters["q"], filters["category"], filters["start_date"], filters["end_date"]]
    )

    return render_template(
        "transactions.html",
        active_page="transactions",
        expenses=rows,
        filters=filters,
        filtered_total=filtered_total,
        has_filters=has_filters,
    )


@app.route("/add", methods=["GET", "POST"])
def add_expense():
    """Display and handle the Add Expense form."""
    if request.method == "POST":
        cleaned, errors = validate_expense_form(request.form)
        if errors:
            for err in errors:
                flash(err, "error")
            return render_template(
                "add_expense.html",
                active_page="add",
                form_data=cleaned,
                is_edit=False,
            ), 400

        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO expenses (title, amount, category, date, payment_method, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["amount"],
                cleaned["category"],
                cleaned["date"],
                cleaned["payment_method"],
                cleaned["notes"],
            ),
        )
        conn.commit()
        conn.close()

        flash(f"Added \"{cleaned['title']}\" ({format_inr(cleaned['amount'])}).", "success")
        return redirect(url_for("transactions"))

    default_data = {
        "title": "",
        "amount": "",
        "category": "Food",
        "date": date.today().isoformat(),
        "payment_method": "UPI",
        "notes": "",
    }
    return render_template(
        "add_expense.html",
        active_page="add",
        form_data=default_data,
        is_edit=False,
    )


@app.route("/api/expenses/<int:expense_id>")
def api_get_expense(expense_id):
    """Return a single expense as JSON (used to populate the Edit modal)."""
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,)).fetchone()
    conn.close()

    if row is None:
        return jsonify({"error": "Expense not found."}), 404
    return jsonify(dict(row))


@app.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit_expense(expense_id):
    """Edit an existing expense (works via modal POST or standalone edit page)."""
    conn = get_db_connection()
    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()

    if expense is None:
        conn.close()
        flash("Expense not found.", "error")
        return redirect(url_for("transactions"))

    if request.method == "POST":
        cleaned, errors = validate_expense_form(request.form)
        next_url = request.form.get("next", "").strip()
        # Only allow redirecting to safe internal paths
        safe_redirect = (
            next_url.rstrip("?")
            if next_url.startswith("/") and not next_url.startswith("//")
            else url_for("transactions")
        )

        if errors:
            conn.close()
            for err in errors:
                flash(err, "error")
            if request.form.get("from_modal") == "1":
                return redirect(safe_redirect)
            return render_template(
                "add_expense.html",
                active_page="transactions",
                form_data=cleaned,
                is_edit=True,
                expense_id=expense_id,
            ), 400

        conn.execute(
            """
            UPDATE expenses
            SET title = ?, amount = ?, category = ?, date = ?, payment_method = ?, notes = ?
            WHERE id = ?
            """,
            (
                cleaned["title"],
                cleaned["amount"],
                cleaned["category"],
                cleaned["date"],
                cleaned["payment_method"],
                cleaned["notes"],
                expense_id,
            ),
        )
        conn.commit()
        conn.close()

        flash(f"Updated \"{cleaned['title']}\" ({format_inr(cleaned['amount'])}).", "success")
        return redirect(safe_redirect)

    conn.close()
    return render_template(
        "add_expense.html",
        active_page="transactions",
        form_data=dict(expense),
        is_edit=True,
        expense_id=expense_id,
    )


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    """Delete an expense by ID."""
    next_url = request.form.get("next", "").strip()
    safe_redirect = next_url if next_url.startswith("/") and not next_url.startswith("//") else url_for("transactions")

    conn = get_db_connection()
    expense = conn.execute(
        "SELECT title FROM expenses WHERE id = ?", (expense_id,)
    ).fetchone()

    if expense is None:
        conn.close()
        flash("Expense not found or already deleted.", "error")
        return redirect(safe_redirect)

    conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()
    conn.close()

    flash(f"Deleted \"{expense['title']}\".", "success")
    return redirect(safe_redirect)


@app.route("/budget", methods=["POST"])
def update_budget():
    """Update the monthly spending budget stored in SQLite."""
    raw = request.form.get("monthly_budget", "").strip()
    try:
        budget = round(float(raw), 2)
        if not math.isfinite(budget) or budget <= 0:
            raise ValueError
        if budget > 100_000_000:
            raise ValueError
    except ValueError:
        flash("Monthly budget must be a valid amount greater than ₹0.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO settings (key, value) VALUES ('monthly_budget', ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (str(budget),),
    )
    conn.commit()
    conn.close()

    flash(f"Monthly budget updated to {format_inr(budget)}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/export")
def export_csv():
    """Download the currently filtered transactions as a CSV file."""
    where_sql, params, order_sql, _ = build_filtered_query(request.args)
    conn = get_db_connection()
    rows = conn.execute(
        f"SELECT title, amount, category, date, payment_method, notes FROM expenses {where_sql} ORDER BY {order_sql}",
        params,
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Title", "Amount (INR)", "Category", "Date", "Payment Method", "Notes"])
    for row in rows:
        writer.writerow([
            _safe_csv_cell(row["title"]),
            f"{float(row['amount']):.2f}",
            row["category"],
            row["date"],
            row["payment_method"],
            _safe_csv_cell(row["notes"]),
        ])

    filename = f"expenses_{date.today().isoformat()}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    # Runs Flask's development server accessible both locally and inside Docker
    app.run(host="0.0.0.0", port=5000, debug=False)