from flask import session, Blueprint, render_template, request, redirect, jsonify
from database import create_table, get_db_conn
import requests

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


@costs.route("/")
def costs_index():
    return render_template("costs/index.html")


@costs.route("/query", methods=["GET", "POST"])
def costs_index():
    if request.method == "POST":
        query = request.form.get("query")
    else:
        query = "SLECT * FROM costs ORDER BY id"

    conn, cur = get_db_conn()

    cur.execute(query)
    data = cur.fetchall()

    cur.exectue("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'costs'
        ORDER BY ordinal_position
    """)
    columns = cur.fetchone()
    conn.close()

    return render_template("costs/index.html", columns, data)


