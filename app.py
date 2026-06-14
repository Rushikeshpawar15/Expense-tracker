import json
import os
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

FILE = "expenses.json"


def load_expenses():
    if os.path.exists(FILE):
        with open(FILE, "r") as f:
            return json.load(f)
    return []


def save_expenses(expenses):
    with open(FILE, "w") as f:
        json.dump(expenses, f, indent=4)


# ── GET /api/expenses ─────────────────────────────────────────────────────────
@app.route("/api/expenses", methods=["GET"])
def get_expenses():
    expenses = load_expenses()

    category = request.args.get("category", "").strip()
    month    = request.args.get("month", "").strip()   # format: YYYY-MM

    if category:
        expenses = [e for e in expenses if e["category"].lower() == category.lower()]
    if month:
        expenses = [e for e in expenses if e["date"].startswith(month)]

    # attach index as id so the frontend can reference it for delete
    result = [{"id": i, **e} for i, e in enumerate(expenses)]
    return jsonify(result)


# ── POST /api/expenses ────────────────────────────────────────────────────────
@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json()

    date_input  = (data.get("date") or "").strip()
    category    = (data.get("category") or "").strip().title()
    description = (data.get("description") or "").strip()
    amount      = data.get("amount")

    if not date_input:
        date_input = datetime.today().strftime("%Y-%m-%d")
    else:
        try:
            datetime.strptime(date_input, "%Y-%m-%d")
        except ValueError:
            return jsonify({"error": "Invalid date format. Use YYYY-MM-DD."}), 400

    if not category:
        return jsonify({"error": "Category cannot be empty."}), 400

    try:
        amount = float(amount)
        if amount <= 0:
            return jsonify({"error": "Amount must be greater than zero."}), 400
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid amount."}), 400

    expense = {
        "date":        date_input,
        "category":    category,
        "description": description,
        "amount":      amount,
    }

    expenses = load_expenses()
    expenses.append(expense)
    save_expenses(expenses)
    return jsonify({"message": "Expense added.", "expense": expense}), 201


# ── DELETE /api/expenses/<id> ─────────────────────────────────────────────────
@app.route("/api/expenses/<int:idx>", methods=["DELETE"])
def delete_expense(idx):
    expenses = load_expenses()
    if idx < 0 or idx >= len(expenses):
        return jsonify({"error": "Expense not found."}), 404

    removed = expenses.pop(idx)
    save_expenses(expenses)
    return jsonify({"message": "Deleted.", "expense": removed})


# ── GET /api/summary ──────────────────────────────────────────────────────────
@app.route("/api/summary", methods=["GET"])
def get_summary():
    expenses = load_expenses()

    total      = sum(e["amount"] for e in expenses)
    count      = len(expenses)
    avg        = (total / count) if count else 0

    this_month_key = datetime.today().strftime("%Y-%m")
    this_month = sum(e["amount"] for e in expenses if e["date"].startswith(this_month_key))

    by_category = {}
    by_month    = {}
    for e in expenses:
        by_category[e["category"]] = by_category.get(e["category"], 0) + e["amount"]
        month_key = e["date"][:7]
        by_month[month_key]        = by_month.get(month_key, 0) + e["amount"]

    return jsonify({
        "total":       total,
        "this_month":  this_month,
        "avg":         avg,
        "count":       count,
        "by_category": by_category,
        "by_month":    by_month,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)