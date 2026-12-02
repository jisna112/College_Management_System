from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from db import fetch_all, fetch_one, execute_query, get_db_cursor
from utils.decorators import login_required
from utils.validators import DEPARTMENTS, is_valid_email, is_valid_phone, parse_date

faculty_bp = Blueprint("faculty", __name__, url_prefix="/faculty")


@faculty_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()
    status = request.args.get("status", "").strip()

    query = """
        SELECT f.*,
               COUNT(c.id) AS course_count,
               GROUP_CONCAT(c.course_code ORDER BY c.course_code SEPARATOR ', ') AS assigned_courses
        FROM faculty f
        LEFT JOIN courses c ON c.faculty_id = f.id
        WHERE 1=1
    """
    params = []
    if q:
        like_q = f"%{q}%"
        query += " AND (f.faculty_code LIKE %s OR f.full_name LIKE %s OR f.email LIKE %s OR f.designation LIKE %s)"
        params.extend([like_q, like_q, like_q, like_q])
    if department:
        query += " AND f.department = %s"
        params.append(department)
    if status:
        query += " AND f.status = %s"
        params.append(status)

    query += " GROUP BY f.id ORDER BY f.id DESC"
    faculty_list = fetch_all(query, tuple(params))

    return render_template(
        "faculty/index.html",
        faculty_list=faculty_list,
        departments=DEPARTMENTS,
        q=q,
        selected_department=department,
        selected_status=status,
    )


def _validate_faculty_form(form):
    errors = []
    faculty_code = form.get("faculty_code", "").strip().upper()
    full_name = form.get("full_name", "").strip()
    email = form.get("email", "").strip().lower()
    phone = form.get("phone", "").strip()
    department = form.get("department", "").strip()
    designation = form.get("designation", "").strip()
    qualification = form.get("qualification", "").strip()
    hire_date = parse_date(form.get("hire_date"))
    status = form.get("status", "Active").strip()
    course_ids = [int(cid) for cid in form.getlist("course_ids") if cid.isdigit()]

    if not faculty_code or len(faculty_code) > 30:
        errors.append("Valid Faculty ID (up to 30 characters) is required.")
    if not full_name or len(full_name) < 2:
        errors.append("Full name must be at least 2 characters.")
    if not is_valid_email(email):
        errors.append("Please enter a valid email address.")
    if not is_valid_phone(phone):
        errors.append("Please enter a valid phone number.")
    if not department:
        errors.append("Department is required.")
    if not designation:
        errors.append("Designation is required.")
    if not qualification:
        errors.append("Qualification is required.")
    if hire_date is None:
        errors.append("Please enter a valid hire date.")
    if status not in ("Active", "On Leave", "Inactive"):
        errors.append("Invalid faculty status.")

    data = {
        "faculty_code": faculty_code,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "department": department,
        "designation": designation,
        "qualification": qualification,
        "hire_date": hire_date.isoformat() if hire_date else "",
        "status": status,
    }
    return data, course_ids, errors


@faculty_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    all_courses = fetch_all("SELECT id, course_code, course_name, faculty_id FROM courses ORDER BY course_code")

    if request.method == "POST":
        data, course_ids, errors = _validate_faculty_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "faculty/form.html",
                faculty=data,
                departments=DEPARTMENTS,
                courses=all_courses,
                selected_courses=course_ids,
                mode="add",
            ), 400

        try:
            with get_db_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    INSERT INTO faculty
                        (faculty_code, full_name, email, phone, department, designation, qualification, hire_date, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        data["faculty_code"],
                        data["full_name"],
                        data["email"],
                        data["phone"],
                        data["department"],
                        data["designation"],
                        data["qualification"],
                        data["hire_date"],
                        data["status"],
                    ),
                )
                faculty_id = cursor.lastrowid
                if course_ids:
                    placeholders = ", ".join(["%s"] * len(course_ids))
                    cursor.execute(
                        f"UPDATE courses SET faculty_id = %s WHERE id IN ({placeholders})",
                        tuple([faculty_id] + course_ids),
                    )
            flash(f"Faculty member '{data['full_name']}' added successfully.", "success")
            return redirect(url_for("faculty.index"))
        except mysql.connector.IntegrityError:
            flash("A faculty member with that Faculty ID or Email already exists.", "danger")
            return render_template(
                "faculty/form.html",
                faculty=data,
                departments=DEPARTMENTS,
                courses=all_courses,
                selected_courses=course_ids,
                mode="add",
            ), 409

    default_data = {"hire_date": date.today().isoformat(), "status": "Active"}
    return render_template(
        "faculty/form.html",
        faculty=default_data,
        departments=DEPARTMENTS,
        courses=all_courses,
        selected_courses=[],
        mode="add",
    )


@faculty_bp.route("/<int:faculty_id>/edit", methods=["GET", "POST"])
@login_required
def edit(faculty_id):
    faculty = fetch_one("SELECT * FROM faculty WHERE id = %s", (faculty_id,))
    if not faculty:
        flash("Faculty member not found.", "warning")
        return redirect(url_for("faculty.index"))

    all_courses = fetch_all("SELECT id, course_code, course_name, faculty_id FROM courses ORDER BY course_code")
    assigned_ids = [c["id"] for c in all_courses if c["faculty_id"] == faculty_id]

    if request.method == "POST":
        data, course_ids, errors = _validate_faculty_form(request.form)
        data["id"] = faculty_id
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "faculty/form.html",
                faculty=data,
                departments=DEPARTMENTS,
                courses=all_courses,
                selected_courses=course_ids,
                mode="edit",
            ), 400

        try:
            with get_db_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    UPDATE faculty
                    SET faculty_code = %s, full_name = %s, email = %s, phone = %s,
                        department = %s, designation = %s, qualification = %s, hire_date = %s, status = %s
                    WHERE id = %s
                    """,
                    (
                        data["faculty_code"],
                        data["full_name"],
                        data["email"],
                        data["phone"],
                        data["department"],
                        data["designation"],
                        data["qualification"],
                        data["hire_date"],
                        data["status"],
                        faculty_id,
                    ),
                )
                # Clear existing assignments for this faculty and set newly selected ones
                cursor.execute("UPDATE courses SET faculty_id = NULL WHERE faculty_id = %s", (faculty_id,))
                if course_ids:
                    placeholders = ", ".join(["%s"] * len(course_ids))
                    cursor.execute(
                        f"UPDATE courses SET faculty_id = %s WHERE id IN ({placeholders})",
                        tuple([faculty_id] + course_ids),
                    )
            flash(f"Faculty member '{data['full_name']}' updated successfully.", "success")
            return redirect(url_for("faculty.index"))
        except mysql.connector.IntegrityError:
            flash("Another faculty member already uses that Faculty ID or Email.", "danger")
            return render_template(
                "faculty/form.html",
                faculty=data,
                departments=DEPARTMENTS,
                courses=all_courses,
                selected_courses=course_ids,
                mode="edit",
            ), 409

    faculty["hire_date"] = faculty["hire_date"].isoformat() if faculty.get("hire_date") else ""
    return render_template(
        "faculty/form.html",
        faculty=faculty,
        departments=DEPARTMENTS,
        courses=all_courses,
        selected_courses=assigned_ids,
        mode="edit",
    )


@faculty_bp.route("/<int:faculty_id>/delete", methods=["POST"])
@login_required
def delete(faculty_id):
    faculty = fetch_one("SELECT full_name FROM faculty WHERE id = %s", (faculty_id,))
    if not faculty:
        flash("Faculty member not found.", "warning")
        return redirect(url_for("faculty.index"))

    execute_query("DELETE FROM faculty WHERE id = %s", (faculty_id,))
    flash(f"Faculty member '{faculty['full_name']}' deleted.", "success")
    return redirect(url_for("faculty.index"))
