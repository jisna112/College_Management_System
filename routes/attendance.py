from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute_query, get_db_cursor
from utils.decorators import login_required
from utils.validators import parse_date

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@attendance_bp.route("/mark", methods=["GET", "POST"])
@login_required
def mark():
    courses = fetch_all("SELECT id, course_code, course_name FROM courses ORDER BY course_code")
    selected_course_id = request.values.get("course_id", type=int)
    selected_date_str = request.values.get("attendance_date", date.today().isoformat())
    selected_date = parse_date(selected_date_str) or date.today()

    if not selected_course_id and courses:
        selected_course_id = courses[0]["id"]

    if request.method == "POST":
        if not selected_course_id:
            flash("Please select a valid course.", "danger")
            return redirect(url_for("attendance.mark"))

        enrolled_students = fetch_all(
            """
            SELECT s.id
            FROM student_courses sc
            JOIN students s ON sc.student_id = s.id
            WHERE sc.course_id = %s
            """,
            (selected_course_id,),
        )
        if not enrolled_students:
            flash("No students are enrolled in the selected course.", "warning")
            return redirect(url_for("attendance.mark", course_id=selected_course_id, attendance_date=selected_date.isoformat()))

        records = []
        for stu in enrolled_students:
            sid = stu["id"]
            status = request.form.get(f"status_{sid}", "Present")
            if status not in ("Present", "Absent", "Late"):
                status = "Present"
            remarks = request.form.get(f"remarks_{sid}", "").strip()[:255] or None
            records.append((sid, selected_course_id, selected_date.isoformat(), status, remarks))

        with get_db_cursor(commit=True) as cursor:
            cursor.executemany(
                """
                INSERT INTO attendance (student_id, course_id, attendance_date, status, remarks)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE status = VALUES(status), remarks = VALUES(remarks)
                """,
                records,
            )

        flash(
            f"Attendance saved for {len(records)} student(s) on {selected_date.isoformat()}.",
            "success",
        )
        return redirect(
            url_for("attendance.mark", course_id=selected_course_id, attendance_date=selected_date.isoformat())
        )

    students_for_course = []
    selected_course = None
    if selected_course_id:
        selected_course = fetch_one("SELECT * FROM courses WHERE id = %s", (selected_course_id,))
        students_for_course = fetch_all(
            """
            SELECT s.id, s.student_code, s.full_name, s.department,
                   a.status AS existing_status, a.remarks AS existing_remarks
            FROM student_courses sc
            JOIN students s ON sc.student_id = s.id
            LEFT JOIN attendance a
                ON a.student_id = s.id
               AND a.course_id = sc.course_id
               AND a.attendance_date = %s
            WHERE sc.course_id = %s
            ORDER BY s.student_code
            """,
            (selected_date.isoformat(), selected_course_id),
        )

    return render_template(
        "attendance/mark.html",
        courses=courses,
        selected_course=selected_course,
        selected_course_id=selected_course_id,
        selected_date=selected_date.isoformat(),
        students=students_for_course,
    )


@attendance_bp.route("/reports")
@login_required
def reports():
    courses = fetch_all("SELECT id, course_code, course_name FROM courses ORDER BY course_code")
    students = fetch_all("SELECT id, student_code, full_name FROM students ORDER BY student_code")

    course_id = request.args.get("course_id", type=int)
    student_id = request.args.get("student_id", type=int)
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    where_clauses = ["1=1"]
    params = []
    if course_id:
        where_clauses.append("a.course_id = %s")
        params.append(course_id)
    if student_id:
        where_clauses.append("a.student_id = %s")
        params.append(student_id)
    if parse_date(date_from):
        where_clauses.append("a.attendance_date >= %s")
        params.append(date_from)
    if parse_date(date_to):
        where_clauses.append("a.attendance_date <= %s")
        params.append(date_to)

    where_sql = " AND ".join(where_clauses)

    summary = fetch_all(
        f"""
        SELECT s.id AS student_id, s.student_code, s.full_name, s.department,
               c.course_code, c.course_name,
               COUNT(a.id) AS total_classes,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
               SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_count,
               SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_count,
               ROUND(
                   (SUM(CASE WHEN a.status IN ('Present', 'Late') THEN 1 ELSE 0 END) / COUNT(a.id)) * 100,
                   1
               ) AS attendance_pct
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        JOIN courses c ON a.course_id = c.id
        WHERE {where_sql}
        GROUP BY s.id, c.id
        ORDER BY s.student_code, c.course_code
        """,
        tuple(params),
    )

    logs = fetch_all(
        f"""
        SELECT a.id, a.attendance_date, a.status, a.remarks,
               s.student_code, s.full_name, c.course_code, c.course_name
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        JOIN courses c ON a.course_id = c.id
        WHERE {where_sql}
        ORDER BY a.attendance_date DESC, c.course_code, s.student_code
        LIMIT 100
        """,
        tuple(params),
    )

    return render_template(
        "attendance/report.html",
        courses=courses,
        students=students,
        summary=summary,
        logs=logs,
        selected_course_id=course_id,
        selected_student_id=student_id,
        date_from=date_from,
        date_to=date_to,
    )


@attendance_bp.route("/<int:att_id>/delete", methods=["POST"])
@login_required
def delete_log(att_id):
    execute_query("DELETE FROM attendance WHERE id = %s", (att_id,))
    flash("Attendance entry removed.", "success")
    return redirect(url_for("attendance.reports"))
