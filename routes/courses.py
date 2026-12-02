from flask import Blueprint, render_template, request, redirect, url_for, flash
import mysql.connector
from db import fetch_all, fetch_one, execute_query, get_db_cursor
from utils.decorators import login_required
from utils.validators import DEPARTMENTS, parse_int

courses_bp = Blueprint("courses", __name__, url_prefix="/courses")


@courses_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    department = request.args.get("department", "").strip()

    query = """
        SELECT c.*, f.full_name AS faculty_name, f.faculty_code,
               COUNT(sc.student_id) AS enrolled_count
        FROM courses c
        LEFT JOIN faculty f ON c.faculty_id = f.id
        LEFT JOIN student_courses sc ON sc.course_id = c.id
        WHERE 1=1
    """
    params = []
    if q:
        like_q = f"%{q}%"
        query += " AND (c.course_code LIKE %s OR c.course_name LIKE %s OR f.full_name LIKE %s)"
        params.extend([like_q, like_q, like_q])
    if department:
        query += " AND c.department = %s"
        params.append(department)

    query += " GROUP BY c.id ORDER BY c.course_code ASC"
    courses = fetch_all(query, tuple(params))

    return render_template(
        "courses/index.html",
        courses=courses,
        departments=DEPARTMENTS,
        q=q,
        selected_department=department,
    )


def _validate_course_form(form):
    errors = []
    course_code = form.get("course_code", "").strip().upper()
    course_name = form.get("course_name", "").strip()
    department = form.get("department", "").strip()
    credits = parse_int(form.get("credits"), min_val=1, max_val=10)
    semester = parse_int(form.get("semester"), min_val=1, max_val=12)
    faculty_id_raw = form.get("faculty_id", "").strip()
    faculty_id = int(faculty_id_raw) if faculty_id_raw.isdigit() else None
    description = form.get("description", "").strip()

    if not course_code or len(course_code) > 20:
        errors.append("Valid Course Code (up to 20 characters) is required.")
    if not course_name or len(course_name) < 2:
        errors.append("Course name is required.")
    if not department:
        errors.append("Department is required.")
    if credits is None:
        errors.append("Credits must be between 1 and 10.")
    if semester is None:
        errors.append("Semester must be between 1 and 12.")

    data = {
        "course_code": course_code,
        "course_name": course_name,
        "department": department,
        "credits": credits or 3,
        "semester": semester or 1,
        "faculty_id": faculty_id,
        "description": description,
    }
    return data, errors


@courses_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    faculty_list = fetch_all("SELECT id, faculty_code, full_name, department FROM faculty ORDER BY full_name")

    if request.method == "POST":
        data, errors = _validate_course_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "courses/form.html",
                course=data,
                departments=DEPARTMENTS,
                faculty_list=faculty_list,
                mode="add",
            ), 400

        try:
            execute_query(
                """
                INSERT INTO courses (course_code, course_name, department, credits, semester, faculty_id, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    data["course_code"],
                    data["course_name"],
                    data["department"],
                    data["credits"],
                    data["semester"],
                    data["faculty_id"],
                    data["description"],
                ),
            )
            flash(f"Course '{data['course_code']} - {data['course_name']}' added successfully.", "success")
            return redirect(url_for("courses.index"))
        except mysql.connector.IntegrityError:
            flash("A course with that Course Code already exists.", "danger")
            return render_template(
                "courses/form.html",
                course=data,
                departments=DEPARTMENTS,
                faculty_list=faculty_list,
                mode="add",
            ), 409

    return render_template(
        "courses/form.html",
        course={"credits": 3, "semester": 1},
        departments=DEPARTMENTS,
        faculty_list=faculty_list,
        mode="add",
    )


@courses_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
def edit(course_id):
    course = fetch_one("SELECT * FROM courses WHERE id = %s", (course_id,))
    if not course:
        flash("Course not found.", "warning")
        return redirect(url_for("courses.index"))

    faculty_list = fetch_all("SELECT id, faculty_code, full_name, department FROM faculty ORDER BY full_name")

    if request.method == "POST":
        data, errors = _validate_course_form(request.form)
        data["id"] = course_id
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "courses/form.html",
                course=data,
                departments=DEPARTMENTS,
                faculty_list=faculty_list,
                mode="edit",
            ), 400

        try:
            execute_query(
                """
                UPDATE courses
                SET course_code = %s, course_name = %s, department = %s,
                    credits = %s, semester = %s, faculty_id = %s, description = %s
                WHERE id = %s
                """,
                (
                    data["course_code"],
                    data["course_name"],
                    data["department"],
                    data["credits"],
                    data["semester"],
                    data["faculty_id"],
                    data["description"],
                    course_id,
                ),
            )
            flash(f"Course '{data['course_code']}' updated successfully.", "success")
            return redirect(url_for("courses.index"))
        except mysql.connector.IntegrityError:
            flash("Another course already uses that Course Code.", "danger")
            return render_template(
                "courses/form.html",
                course=data,
                departments=DEPARTMENTS,
                faculty_list=faculty_list,
                mode="edit",
            ), 409

    return render_template(
        "courses/form.html",
        course=course,
        departments=DEPARTMENTS,
        faculty_list=faculty_list,
        mode="edit",
    )


@courses_bp.route("/<int:course_id>/assign", methods=["GET", "POST"])
@login_required
def assign(course_id):
    course = fetch_one(
        """
        SELECT c.*, f.full_name AS faculty_name
        FROM courses c LEFT JOIN faculty f ON c.faculty_id = f.id
        WHERE c.id = %s
        """,
        (course_id,),
    )
    if not course:
        flash("Course not found.", "warning")
        return redirect(url_for("courses.index"))

    faculty_list = fetch_all("SELECT id, faculty_code, full_name, department FROM faculty ORDER BY full_name")
    all_students = fetch_all(
        "SELECT id, student_code, full_name, department, semester, status FROM students ORDER BY student_code"
    )

    if request.method == "POST":
        faculty_id_raw = request.form.get("faculty_id", "").strip()
        faculty_id = int(faculty_id_raw) if faculty_id_raw.isdigit() else None
        selected_student_ids = {int(sid) for sid in request.form.getlist("student_ids") if sid.isdigit()}

        with get_db_cursor(commit=True) as cursor:
            cursor.execute("UPDATE courses SET faculty_id = %s WHERE id = %s", (faculty_id, course_id))
            cursor.execute("DELETE FROM student_courses WHERE course_id = %s", (course_id,))
            if selected_student_ids:
                cursor.executemany(
                    "INSERT INTO student_courses (student_id, course_id) VALUES (%s, %s)",
                    [(sid, course_id) for sid in sorted(selected_student_ids)],
                )

        flash(f"Assignments updated for '{course['course_code']} - {course['course_name']}'.", "success")
        return redirect(url_for("courses.assign", course_id=course_id))

    enrolled_rows = fetch_all("SELECT student_id FROM student_courses WHERE course_id = %s", (course_id,))
    enrolled_ids = {row["student_id"] for row in enrolled_rows}

    return render_template(
        "courses/assign.html",
        course=course,
        faculty_list=faculty_list,
        students=all_students,
        enrolled_ids=enrolled_ids,
    )


@courses_bp.route("/<int:course_id>/delete", methods=["POST"])
@login_required
def delete(course_id):
    course = fetch_one("SELECT course_code, course_name FROM courses WHERE id = %s", (course_id,))
    if not course:
        flash("Course not found.", "warning")
        return redirect(url_for("courses.index"))

    execute_query("DELETE FROM courses WHERE id = %s", (course_id,))
    flash(f"Course '{course['course_code']} - {course['course_name']}' deleted.", "success")
    return redirect(url_for("courses.index"))
