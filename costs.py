from flask import session, Blueprint, render_template, request, redirect, jsonify
from database import create_table, get_db_conn
from datetime import datetime, timedelta
from io import TextIOWrapper
from decimal import Decimal, InvalidOperation
import requests
import csv

costs = Blueprint("costs", __name__)


@costs.before_request
def check_table():
    create_table("""
        CREATE TABLE IF NOT EXISTS costs (
            id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            date DATE NOT NULL,
            time TIME,
            vendor TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL,
            gross_cost NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
            bank TEXT NOT NULL,
            day_to_day BOOLEAN NOT NULL DEFAULT TRUE,
            covered_cost NUMERIC(10, 2) NOT NULL DEFAULT 0.00
        )
    """)


@costs.route("/", methods=["GET", "POST"])
def costs_index():
    conn, cur = get_db_conn()

    categories_query = """
        SELECT DISTINCT category
        FROM costs
        ORDER BY category
    """
    cur.execute(categories_query)
    categories = [row[0] for row in cur.fetchall()]
    categories_filter = {}
    for category in categories:
        categories_filter[category] = True

    if request.method == "POST":
        today = datetime.today().date()
        start_date = today - timedelta(days=77)
        for category in categories_filter:
            categories_filter[category] = request.form.get(category)
    else:
        today = datetime.today().date()
        start_date = today - timedelta(days=77)

    main_query = """
        SELECT *
        FROM costs
        WHERE date >= %s AND date <= %s
            AND category = ANY(%s)
        ORDER BY id
    """

    category_query = """
        SELECT category, SUM(gross_cost) AS total_expenses
        FROM costs
        WHERE date >= %s AND date <= %s
            AND category = ANY(%s)
        GROUP BY category
        ORDER BY total_expenses DESC
    """

    daily_totals_query = """
        SELECT date, SUM(gross_cost)
        FROM costs
        WHERE date >= %s AND date <= %s
            AND category = ANY(%s)
        GROUP BY date
        ORDER BY date
    """

    selected_categories = [
        category
        for category, enabled in categories_filter.items()
        if enabled
    ]
    all_params = (start_date, today, selected_categories)

    # main data
    cur.execute(main_query, all_params)
    columns = [column.name for column in cur.description] if cur.description else []
    data = cur.fetchall() if columns else []

    # category data
    cur.execute(category_query, all_params)
    category_totals = cur.fetchall()

    # daily data
    cur.execute(daily_totals_query, all_params)
    daily_totals = dict(cur.fetchall())

    chart_labels = []
    cumulative_totals = []
    cumulative = Decimal("0")
    day = start_date

    while day <= today:
        cumulative += daily_totals.get(day, Decimal("0"))
        chart_labels.append(day.isoformat())
        cumulative_totals.append(float(cumulative))
        day += timedelta(days=1)

    conn.close()

    return render_template(
        "costs/index.html",
        columns=columns,
        data=data,
        category_totals=category_totals,
        chart_labels=chart_labels,
        cumulative_totals=cumulative_totals,
        categories_filter=categories_filter
    )


@costs.route("/query", methods=["GET", "POST"])
def costs_query():
    if request.method == "POST":
        query = request.form.get("query").strip()
    else:
        query = "SELECT * FROM costs ORDER BY id"

    conn, cur = get_db_conn()

    cur.execute(query)
    
    columns = [column.name for column in cur.description] if cur.description else []
    data = cur.fetchall() if columns else []
    conn.close()

    return render_template("costs/query.html", query=query, columns=columns, data=data)


@costs.route("/csv", methods=["GET"])
def csv_page():
    return render_template("costs/csv.html")


@costs.route("/load_csv", methods=["POST"])
def load_all_from_csv():
    csv_file = request.files.get("csv_file")

    if csv_file is None or csv_file.filename == "":
        return "No CSV file uploaded", 400

    text_file = TextIOWrapper(
        csv_file.stream,
        encoding="utf-8-sig",
        newline="",
    )

    lines = text_file.readlines()

    # The export may contain a blank line before the real header.
    header_index = None
    for index, line in enumerate(lines):
        header = next(csv.reader([line]))
        cleaned_header = [value.strip() for value in header]

        if "Date" in cleaned_header and "Vendor" in cleaned_header:
            header_index = index
            break

    if header_index is None:
        return "CSV header could not be found", 400

    fieldnames = [value.strip() for value in next(csv.reader([lines[header_index]]))]
    reader = csv.DictReader(lines[header_index + 1:], fieldnames=fieldnames)
    rows = []

    for row in reader:
        date_text = (row.get("Date") or "").strip()

        if not date_text:
            continue

        try:
            expense_date = datetime.strptime(date_text, "%d/%m/%Y").date()
        except ValueError:
            continue

        time_text = (row.get("Time") or "").strip()

        def parse_pounds(value):
            cleaned = (value or "").replace("£", "").replace(",", "").strip()
            return Decimal(cleaned or "0")

        try:
            expense_time = (
                datetime.strptime(time_text, "%H:%M").time()
                if time_text
                else None
            )

            rows.append((
                expense_date,
                expense_time,
                (row.get("Vendor") or "").strip(),
                (row.get("Description") or "").strip(),
                (row.get("Category") or "").strip(),
                parse_pounds(row.get("Amount")),
                (row.get("Card") or "").strip(),
                (row.get("Day-To-Day") or "").strip().upper() == "TRUE",
                parse_pounds(row.get("Covered")),
            ))
        except (ValueError, InvalidOperation):
            continue

    if not rows:
        return "CSV contained no valid cost rows", 400

    conn, cur = get_db_conn()

    try:
        cur.execute("TRUNCATE TABLE costs RESTART IDENTITY")
        cur.executemany(
            """
            INSERT INTO costs (
                date,
                time,
                vendor,
                note,
                category,
                gross_cost,
                bank,
                day_to_day,
                covered_cost
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            rows,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return redirect("/costs")