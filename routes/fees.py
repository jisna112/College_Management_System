from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute_query, get_db_cursor
from utils.decorators import login_required
from utils.validators import parse_date, parse_float

fees_bp = Blueprint("fees", __name__, url_prefix="/fees")


@fees_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()

    query = """
        SELECT f.*, (f.total_amount - f.paid_amount) AS pending_amount,
               s.student_code, s.full_name, s.department
        FROM fees f
        JOIN students s ON f.student_id = s.id
        WHERE 1=1
    """
    params = []
    if q:
        like_q = f"%{q}%"
        query += " AND (s.student_code LIKE %s OR s.full_name LIKE %s OR f.fee_title LIKE %s OR f.academic_term LIKE %s)"
        params.extend([like_q, like_q, like_q, like_q])
    if status:
        query += " AND f.status = %s"
        params.append(status)

    query += " ORDER BY FIELD(f.status, 'Pending', 'Partial', 'Paid'), f.due_date ASC"
    fees = fetch_all(query, tuple(params))

    summary = fetch_one(
        """
        SELECT COALESCE(SUM(total_amount), 0) AS total_billed,
               COALESCE(SUM(paid_amount), 0) AS total_collected,
               COALESCE(SUM(total_amount - paid_amount), 0) AS total_pending,
               SUM(CASE WHEN status IN ('Pending', 'Partial') THEN 1 ELSE 0 END) AS pending_count
        FROM fees
        """
    )

    return render_template(
        "fees/index.html",
        fees=fees,
        summary=summary,
        q=q,
        selected_status=status,
    )


def _validate_fee_form(form, current_paid=0.0):
    errors = []
    student_id_raw = form.get("student_id", "").strip()
    student_id = int(student_id_raw) if student_id_raw.isdigit() else None
    fee_title = form.get("fee_title", "").strip()
    academic_term = form.get("academic_term", "").strip()
    total_amount = parse_float(form.get("total_amount"), min_val=1.0, max_val=1000000.0)
    due_date = parse_date(form.get("due_date"))

    if not student_id:
        errors.append("Please select a student.")
    if not fee_title:
        errors.append("Fee title is required.")
    if not academic_term:
        errors.append("Academic term is required.")
    if total_amount is None:
        errors.append("Total fee amount must be greater than 0.")
    elif total_amount < current_paid:
        errors.append(f"Total amount cannot be less than already paid amount (${current_paid:,.2f}).")
    if due_date is None:
        errors.append("Please enter a valid due date.")

    data = {
        "student_id": student_id,
        "fee_title": fee_title,
        "academic_term": academic_term,
        "total_amount": total_amount or 0.0,
        "due_date": due_date.isoformat() if due_date else "",
    }
    return data, errors


@fees_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    students = fetch_all("SELECT id, student_code, full_name, department FROM students ORDER BY student_code")
    if request.method == "POST":
        data, errors = _validate_fee_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("fees/form.html", fee=data, students=students, mode="add"), 400

        execute_query(
            """
            INSERT INTO fees (student_id, fee_title, academic_term, total_amount, paid_amount, due_date, status)
            VALUES (%s, %s, %s, %s, 0.00, %s, 'Pending')
            """,
            (
                data["student_id"],
                data["fee_title"],
                data["academic_term"],
                data["total_amount"],
                data["due_date"],
            ),
        )
        flash(f"Fee invoice '{data['fee_title']}' created.", "success")
        return redirect(url_for("fees.index"))

    default_fee = {"due_date": date.today().isoformat(), "academic_term": "Fall 2026"}
    return render_template("fees/form.html", fee=default_fee, students=students, mode="add")


@fees_bp.route("/<int:fee_id>/edit", methods=["GET", "POST"])
@login_required
def edit(fee_id):
    fee = fetch_one("SELECT * FROM fees WHERE id = %s", (fee_id,))
    if not fee:
        flash("Fee record not found.", "warning")
        return redirect(url_for("fees.index"))

    students = fetch_all("SELECT id, student_code, full_name, department FROM students ORDER BY student_code")
    if request.method == "POST":
        paid_amount = float(fee["paid_amount"])
        data, errors = _validate_fee_form(request.form, current_paid=paid_amount)
        data["id"] = fee_id
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("fees/form.html", fee=data, students=students, mode="edit"), 400

        if paid_amount >= data["total_amount"]:
            new_status = "Paid"
        elif paid_amount > 0:
            new_status = "Partial"
        else:
            new_status = "Pending"

        execute_query(
            """
            UPDATE fees
            SET student_id = %s, fee_title = %s, academic_term = %s,
                total_amount = %s, due_date = %s, status = %s
            WHERE id = %s
            """,
            (
                data["student_id"],
                data["fee_title"],
                data["academic_term"],
                data["total_amount"],
                data["due_date"],
                new_status,
                fee_id,
            ),
        )
        flash("Fee record updated.", "success")
        return redirect(url_for("fees.index"))

    fee["due_date"] = fee["due_date"].isoformat() if fee.get("due_date") else ""
    return render_template("fees/form.html", fee=fee, students=students, mode="edit")


@fees_bp.route("/<int:fee_id>/pay", methods=["GET", "POST"])
@login_required
def pay(fee_id):
    fee = fetch_one(
        """
        SELECT f.*, (f.total_amount - f.paid_amount) AS pending_amount,
               s.student_code, s.full_name, s.email, s.department
        FROM fees f
        JOIN students s ON f.student_id = s.id
        WHERE f.id = %s
        """,
        (fee_id,),
    )
    if not fee:
        flash("Fee record not found.", "warning")
        return redirect(url_for("fees.index"))

    payments = fetch_all(
        "SELECT * FROM fee_payments WHERE fee_id = %s ORDER BY payment_date DESC, id DESC",
        (fee_id,),
    )

    if request.method == "POST":
        pending = float(fee["pending_amount"])
        if pending <= 0:
            flash("This fee record is already fully paid.", "info")
            return redirect(url_for("fees.pay", fee_id=fee_id))

        amount = parse_float(request.form.get("amount"), min_val=0.01, max_val=pending)
        payment_date = parse_date(request.form.get("payment_date"))
        payment_method = request.form.get("payment_method", "Bank Transfer").strip()
        reference_no = request.form.get("reference_no", "").strip()[:80] or None
        notes = request.form.get("notes", "").strip()[:255] or None

        errors = []
        if amount is None:
            errors.append(f"Payment amount must be between $0.01 and ${pending:,.2f}.")
        if payment_date is None:
            errors.append("Please enter a valid payment date.")
        if payment_method not in ("Cash", "Card", "Bank Transfer", "UPI", "Cheque"):
            errors.append("Invalid payment method.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "fees/payment.html",
                fee=fee,
                payments=payments,
                today=date.today().isoformat(),
            ), 400

        new_paid = round(float(fee["paid_amount"]) + amount, 2)
        total = float(fee["total_amount"])
        new_status = "Paid" if new_paid >= total else "Partial"

        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                INSERT INTO fee_payments (fee_id, student_id, amount, payment_date, payment_method, reference_no, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (fee_id, fee["student_id"], amount, payment_date.isoformat(), payment_method, reference_no, notes),
            )
            cursor.execute(
                "UPDATE fees SET paid_amount = %s, status = %s WHERE id = %s",
                (new_paid, new_status, fee_id),
            )

        flash(f"Recorded payment of ${amount:,.2f}. Status is now '{new_status}'.", "success")
        return redirect(url_for("fees.pay", fee_id=fee_id))

    return render_template(
        "fees/payment.html",
        fee=fee,
        payments=payments,
        today=date.today().isoformat(),
    )


@fees_bp.route("/history")
@login_required
def history():
    q = request.args.get("q", "").strip()
    method = request.args.get("method", "").strip()

    query = """
        SELECT fp.*, s.student_code, s.full_name, f.fee_title, f.academic_term
        FROM fee_payments fp
        JOIN students s ON fp.student_id = s.id
        JOIN fees f ON fp.fee_id = f.id
        WHERE 1=1
    """
    params = []
    if q:
        like_q = f"%{q}%"
        query += " AND (s.student_code LIKE %s OR s.full_name LIKE %s OR fp.reference_no LIKE %s OR f.fee_title LIKE %s)"
        params.extend([like_q, like_q, like_q, like_q])
    if method:
        query += " AND fp.payment_method = %s"
        params.append(method)

    query += " ORDER BY fp.payment_date DESC, fp.id DESC"
    payments = fetch_all(query, tuple(params))

    total_shown = sum(float(p["amount"]) for p in payments)

    return render_template(
        "fees/history.html",
        payments=payments,
        total_shown=total_shown,
        q=q,
        selected_method=method,
    )


@fees_bp.route("/<int:fee_id>/delete", methods=["POST"])
@login_required
def delete(fee_id):
    fee = fetch_one("SELECT fee_title FROM fees WHERE id = %s", (fee_id,))
    if not fee:
        flash("Fee record not found.", "warning")
        return redirect(url_for("fees.index"))

    execute_query("DELETE FROM fees WHERE id = %s", (fee_id,))
    flash(f"Fee record '{fee['fee_title']}' deleted.", "success")
    return redirect(url_for("fees.index"))
