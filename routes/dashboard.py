from flask import Blueprint, render_template
from db import fetch_one, fetch_all
from utils.decorators import login_required

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    student_stats = fetch_one(
        "SELECT COUNT(*) AS total, "
        "SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_count "
        "FROM students"
    )
    faculty_stats = fetch_one(
        "SELECT COUNT(*) AS total, "
        "SUM(CASE WHEN status = 'Active' THEN 1 ELSE 0 END) AS active_count "
        "FROM faculty"
    )
    course_stats = fetch_one("SELECT COUNT(*) AS total FROM courses")

    att_stats = fetch_one(
        "SELECT COUNT(*) AS total_records, "
        "SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_count, "
        "SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END) AS late_count, "
        "SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END) AS absent_count "
        "FROM attendance"
    )

    total_att = att_stats["total_records"] or 0
    attended = (att_stats["present_count"] or 0) + (att_stats["late_count"] or 0)
    attendance_rate = round((attended / total_att) * 100, 1) if total_att > 0 else 0.0

    fee_stats = fetch_one(
        "SELECT COALESCE(SUM(total_amount), 0) AS total_billed, "
        "COALESCE(SUM(paid_amount), 0) AS total_paid, "
        "COALESCE(SUM(total_amount - paid_amount), 0) AS total_pending, "
        "SUM(CASE WHEN status IN ('Pending', 'Partial') THEN 1 ELSE 0 END) AS pending_records "
        "FROM fees"
    )

    dept_rows = fetch_all(
        "SELECT department, COUNT(*) AS count "
        "FROM students GROUP BY department ORDER BY count DESC"
    )

    fee_status_rows = fetch_all(
        "SELECT status, COUNT(*) AS count, COALESCE(SUM(total_amount), 0) AS amount "
        "FROM fees GROUP BY status"
    )

    recent_students = fetch_all(
        "SELECT id, student_code, full_name, department, semester, status, enrollment_date "
        "FROM students ORDER BY id DESC LIMIT 5"
    )

    recent_payments = fetch_all(
        "SELECT fp.id, fp.amount, fp.payment_date, fp.payment_method, "
        "s.student_code, s.full_name, f.fee_title "
        "FROM fee_payments fp "
        "JOIN students s ON fp.student_id = s.id "
        "JOIN fees f ON fp.fee_id = f.id "
        "ORDER BY fp.payment_date DESC, fp.id DESC LIMIT 5"
    )

    upcoming_exams = fetch_all(
        "SELECT e.id, e.exam_name, e.exam_date, e.exam_type, e.max_marks, c.course_code, c.course_name "
        "FROM exams e JOIN courses c ON e.course_id = c.id "
        "ORDER BY e.exam_date DESC LIMIT 5"
    )

    chart_data = {
        "dept_labels": [r["department"] for r in dept_rows],
        "dept_counts": [int(r["count"]) for r in dept_rows],
        "att_counts": [
            int(att_stats["present_count"] or 0),
            int(att_stats["late_count"] or 0),
            int(att_stats["absent_count"] or 0),
        ],
        "fee_labels": [r["status"] for r in fee_status_rows],
        "fee_amounts": [float(r["amount"]) for r in fee_status_rows],
    }

    return render_template(
        "dashboard/index.html",
        student_stats=student_stats,
        faculty_stats=faculty_stats,
        course_stats=course_stats,
        attendance_rate=attendance_rate,
        fee_stats=fee_stats,
        recent_students=recent_students,
        recent_payments=recent_payments,
        upcoming_exams=upcoming_exams,
        chart_data=chart_data,
    )
