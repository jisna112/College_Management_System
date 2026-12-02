from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from db import fetch_all, fetch_one, execute_query
from utils.decorators import login_required
from utils.validators import DEPARTMENTS, is_valid_email, is_valid_phone, parse_date, parse_int

students_bp = Blueprint("students", __name__, url_prefix="/students")


@students_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    status = request.args.get("status", "").strip()

    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if q:
        like_q = f"%{q}%"
        query += " AND (student_code LIKE %s OR full_name LIKE %s OR email LIKE %s OR phone LIKE %s)"
        params.extend([like_q, like_q, like_q, like_q])
    if department:
        query += " AND department = %s"
        params.append(department)
    if status:
        query += " AND status = %s"
        params.append(status)

    query += " ORDER BY id DESC"
    students = fetch_all(query, tuple(params))

    return render_template(
        "students/index.html",
        students=students,
        departments=DEPARTMENTS,
        q=q,
        selected_department=department,
        selected_status=status,
    )


def _validate_student_form(form):
    errors = []
    student_code = form.get("student_code", "").strip().upper()
    full_name = form.get("full_name", "").strip()
    email = form.get("email", "").strip().lower()
    phone = form.get("phone", "").strip()
    address = form.get("address", "").strip()
    department = form.get("department", "").strip()
    semester = parse_int(form.get("semester"), min_val=1, max_val=12)
    enrollment_date = parse_date(form.get("enrollment_date"))
    status = form.get("status", "Active").strip()

    if not student_code or len(student_code) > 30:
        errors.append("Valid Student ID (up to 30 characters) is required.")
    if not full_name or len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    if not is_valid_email(email):
        errors.append("Please provide a valid email address.")
    if not is_valid_phone(phone):
        errors.append("Please provide a valid phone number (7-20 characters).")
    if not address:
        errors.append("Address is required.")
    if not department:
        errors.append("Department is required.")
    if semester is None:
        errors.append("Semester must be a number between 1 and 12.")
    if enrollment_date is None:
        errors.append("Please enter a valid enrollment date.")
    if status not in ("Active", "Inactive", "Graduated"):
        errors.append("Invalid student status.")

    data = {
        "student_code": student_code,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "address": address,
        "department": department,
        "semester": semester or 1,
        "enrollment_date": enrollment_date.isoformat() if enrollment_date else "",
        "status": status,
    }
    return data, errors


@students_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        data, errors = _validate_student_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("students/form.html", student=data, departments=DEPARTMENTS, mode="add"), 400

        try:
            execute_query(
                """
                INSERT INTO students
                    (student_code, full_name, email, phone, address, department, semester, enrollment_date, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    data["student_code"],
                    data["full_name"],
                    data["email"],
                    data["phone"],
                    data["address"],
                    data["department"],
                    data["semester"],
                    data["enrollment_date"],
                    data["status"],
                ),
            )
            flash(f"Student '{data['full_name']}' added successfully.", "success")
            return redirect(url_for("students.index"))
        except mysql.connector.IntegrityError:
            flash("A student with that Student ID or Email already exists.", "danger")
            return render_template("students/form.html", student=data, departments=DEPARTMENTS, mode="add"), 409

    default_data = {"enrollment_date": date.today().isoformat(), "semester": 1, "status": "Active"}
    return render_template("students/form.html", student=default_data, departments=DEPARTMENTS, mode="add")


@students_bp.route("/<int:student_id>")
@login_required
def view(student_id):
    student = fetch_one("SELECT * FROM students WHERE id = %s", (student_id,))
    if not student:
        flash("Student record not found.", "warning")
        return redirect(url_for("students.index"))

    enrolled_courses = fetch_all(
        """
        SELECT c.id, c.course_code, c.course_name, c.credits, c.semester, f.full_name AS faculty_name
        FROM student_courses sc
        JOIN courses c ON sc.course_id = c.id
        LEFT JOIN faculty f ON c.faculty_id = f.id
        WHERE sc.student_id = %s
        ORDER BY c.course_code
        """,
        (student_id,),
    )

    attendance_summary = fetch_all(
        """
        SELECT c.course_code, c.course_name,
               COUNT(a.id) AS total_classes,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
               SUM(CASE WHEN a.status = 'Late' THEN 1 ELSE 0 END) AS late_count,
               SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_count
        FROM student_courses sc
        JOIN courses c ON sc.course_id = c.id
        LEFT JOIN attendance a ON a.student_id = sc.student_id AND a.course_id = sc.course_id
        WHERE sc.student_id = %s
        GROUP BY c.id, c.course_code, c.course_name
        ORDER BY c.course_code
        """,
        (student_id,),
    )

    total_att_classes = sum(row["total_classes"] or 0 for row in attendance_summary)
    total_att_attended = sum((row["present_count"] or 0) + (row["late_count"] or 0) for row in attendance_summary)
    overall_att_pct = round((total_att_attended / total_att_classes) * 100, 1) if total_att_classes > 0 else 0.0

    results = fetch_all(
        """
        SELECT r.marks_obtained, r.grade, r.status, r.remarks,
               e.exam_name, e.exam_date, e.max_marks, e.passing_marks, e.exam_type,
               c.course_code, c.course_name
        FROM results r
        JOIN exams e ON r.exam_id = e.id
        JOIN courses c ON e.course_id = c.id
        WHERE r.student_id = %s
        ORDER BY e.exam_date DESC
        """,
        (student_id,),
    )

    fees = fetch_all(
        "SELECT * FROM fees WHERE student_id = %s ORDER BY due_date DESC",
        (student_id,),
    )

    return render_template(
        "students/view.html",
        student=student,
        enrolled_courses=enrolled_courses,
        attendance_summary=attendance_summary,
        overall_att_pct=overall_att_pct,
        results=results,
        fees=fees,
    )


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit(student_id):
    student = fetch_one("SELECT * FROM students WHERE id = %s", (student_id,))
    if not student:
        flash("Student record not found.", "warning")
        return redirect(url_for("students.index"))

    if request.method == "POST":
        data, errors = _validate_student_form(request.form)
        data["id"] = student_id
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("students/form.html", student=data, departments=DEPARTMENTS, mode="edit"), 400

        try:
            execute_query(
                """
                UPDATE students
                SET student_code = %s, full_name = %s, email = %s, phone = %s,
                    address = %s, department = %s, semester = %s, enrollment_date = %s, status = %s
                WHERE id = %s
                """,
                (
                    data["student_code"],
                    data["full_name"],
                    data["email"],
                    data["phone"],
                    data["address"],
                    data["department"],
                    data["semester"],
                    data["enrollment_date"],
                    data["status"],
                    student_id,
                ),
            )
            flash(f"Student '{data['full_name']}' updated successfully.", "success")
            return redirect(url_for("students.view", student_id=student_id))
        except mysql.connector.IntegrityError:
            flash("Another student already uses that Student ID or Email.", "danger")
            return render_template("students/form.html", student=data, departments=DEPARTMENTS, mode="edit"), 409

    student["enrollment_date"] = student["enrollment_date"].isoformat() if student.get("enrollment_date") else ""
    return render_template("students/form.html", student=student, departments=DEPARTMENTS, mode="edit")


@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@login_required
def delete(student_id):
    student = fetch_one("SELECT full_name FROM students WHERE id = %s", (student_id,))
    if not student:
        flash("Student record not found.", "warning")
        return redirect(url_for("students.index"))

    execute_query("DELETE FROM students WHERE id = %s", (student_id,))
    flash(f"Student '{student['full_name']}' deleted.", "success")
    return redirect(url_for("students.index"))
