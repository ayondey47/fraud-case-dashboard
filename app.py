import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from src.database import (
    init_db, create_case, get_all_cases, get_case, update_case_status,
    delete_case, add_note, get_notes, get_history, search_cases,
    get_summary_stats, STATUSES, PRIORITIES, FRAUD_TYPES,
)
from src.seed import seed_sample_data

app = Flask(__name__)
app.secret_key = os.urandom(24)


@app.before_request
def setup():
    init_db()
    if not hasattr(app, "_seeded"):
        seed_sample_data()
        app._seeded = True


# ── Dashboard ─────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    stats = get_summary_stats()
    recent = get_all_cases()[:10]
    return render_template("index.html", stats=stats, recent=recent)


# ── Case List ─────────────────────────────────────────────────────────────────
@app.route("/cases")
def cases():
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    fraud_type = request.args.get("fraud_type", "")
    query = request.args.get("q", "")

    if query:
        case_list = search_cases(query)
    else:
        case_list = get_all_cases(
            status=status or None,
            priority=priority or None,
            fraud_type=fraud_type or None,
        )

    return render_template("cases.html", cases=case_list,
                           statuses=STATUSES, priorities=PRIORITIES,
                           fraud_types=FRAUD_TYPES,
                           current_status=status, current_priority=priority,
                           current_type=fraud_type, query=query)


# ── Case Detail ───────────────────────────────────────────────────────────────
@app.route("/cases/<int:case_id>")
def case_detail(case_id):
    case = get_case(case_id)
    if not case:
        flash("Case not found.", "danger")
        return redirect(url_for("cases"))
    notes = get_notes(case_id)
    history = get_history(case_id)
    return render_template("case_detail.html", case=case, notes=notes,
                           history=history, statuses=STATUSES, priorities=PRIORITIES)


# ── Create Case ───────────────────────────────────────────────────────────────
@app.route("/cases/new", methods=["GET", "POST"])
def new_case():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        fraud_type = request.form.get("fraud_type", "Other")
        priority = request.form.get("priority", "Medium")
        assigned_to = request.form.get("assigned_to", "").strip()
        amount = float(request.form.get("amount_involved", 0) or 0)
        customer_id = request.form.get("customer_id", "").strip()
        account_number = request.form.get("account_number", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            flash("Case title is required.", "danger")
            return render_template("new_case.html", fraud_types=FRAUD_TYPES,
                                   priorities=PRIORITIES)

        case_id = create_case(title, fraud_type, priority, assigned_to,
                              amount, customer_id, account_number, description)
        flash(f"Case created successfully.", "success")
        return redirect(url_for("case_detail", case_id=case_id))

    return render_template("new_case.html", fraud_types=FRAUD_TYPES, priorities=PRIORITIES)


# ── Update Status ─────────────────────────────────────────────────────────────
@app.route("/cases/<int:case_id>/status", methods=["POST"])
def update_status(case_id):
    new_status = request.form.get("status", "")
    analyst = request.form.get("analyst", "Analyst").strip() or "Analyst"
    if new_status in STATUSES:
        update_case_status(case_id, new_status, analyst)
        flash(f"Status updated to {new_status}.", "success")
    return redirect(url_for("case_detail", case_id=case_id))


# ── Add Note ──────────────────────────────────────────────────────────────────
@app.route("/cases/<int:case_id>/notes", methods=["POST"])
def add_case_note(case_id):
    analyst = request.form.get("analyst", "").strip()
    content = request.form.get("content", "").strip()
    if not analyst or not content:
        flash("Analyst name and note content are required.", "warning")
    else:
        add_note(case_id, analyst, content)
        flash("Note added.", "success")
    return redirect(url_for("case_detail", case_id=case_id))


# ── Delete Case ───────────────────────────────────────────────────────────────
@app.route("/cases/<int:case_id>/delete", methods=["POST"])
def delete_case_route(case_id):
    delete_case(case_id)
    flash("Case deleted.", "success")
    return redirect(url_for("cases"))


# ── API: Stats ────────────────────────────────────────────────────────────────
@app.route("/api/stats")
def api_stats():
    return jsonify(get_summary_stats())


if __name__ == "__main__":
    app.run(debug=True, port=5000)
