from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute_query, get_db_cursor
from utils.decorators import login_required
from utils.validators import parse_date, parse_float, calculate_grade

exams_bp = Blueprint("exams", __name__, url_prefix="/exams")


@exams_bp.route("/")
@login_required
def index():
    exams = fetch_all(
        """
        SELECT e.*, c.course_code, c.course_name,
               COUNT(r.id) AS graded_count,
               ROUND(AVG(r.marks_obtained), 1) AS avg_marks
        FROM exams e
        JOIN courses c ON e.course_id = c.id
        LEFT JOIN results r ON r.exam_id = e.id
        GROUP BY e.id
        ORDER BY e.exam_date DESC, e.id DESC
        """
    )
    return render_template("exams/index.html", exams=exams)


def _validate_exam_form(form):
    errors = []
    exam_name = form.get("exam_name", "").strip()
    course_id_raw = form.get("course_id", "").strip()
    course_id = int(course_id_raw) if course_id_raw.isdigit() else None
    exam_date = parse_date(form.get("exam_date"))
    exam_type = form.get("exam_type", "Final").strip()
    max_marks = parse_float(form.get("max_marks"), min_val=1.0, max_val=1000.0)
    passing_marks = parse_float(form.get("passing_marks"), min_val=0.0, max_val=1000.0)

    if not exam_name or len(exam_name) < 2:
        errors.append("Exam name is required.")
    if not course_id:
        errors.append("Please select a course.")
    if exam_date is None:
        errors.append("Please enter a valid exam date.")
    if exam_type not in ("Midterm", "Final", "Quiz", "Practical"):
        errors.append("Invalid exam type.")
    if max_marks is None:
        errors.append("Maximum marks must be between 1 and 1000.")
    if passing_marks is None:
        errors.append("Passing marks must be a valid positive number.")
    if max_marks is not None and passing_marks is not None and passing_marks > max_marks:
        errors.append("Passing marks cannot exceed maximum marks.")

    data = {
        "exam_name": exam_name,
        "course_id": course_id,
        "exam_date": exam_date.isoformat() if exam_date else "",
        "exam_type": exam_type,
        "max_marks": max_marks or 100,
        "passing_marks": passing_marks if passing_marks is not None else 40,
    }
    return data, errors


@exams_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    courses = fetch_all("SELECT id, course_code, course_name FROM courses ORDER BY course_code")
    if request.method == "POST":
        data, errors = _validate_exam_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("exams/form.html", exam=data, courses=courses, mode="add"), 400

        execute_query(
            """
            INSERT INTO exams (exam_name, course_id, exam_date, max_marks, passing_marks, exam_type)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                data["exam_name"],
                data["course_id"],
                data["exam_date"],
                data["max_marks"],
                data["passing_marks"],
                data["exam_type"],
            ),
        )
        flash(f"Examination '{data['exam_name']}' created successfully.", "success")
        return redirect(url_for("exams.index"))

    default_exam = {"exam_date": date.today().isoformat(), "max_marks": 100, "passing_marks": 40, "exam_type": "Final"}
    return render_template("exams/form.html", exam=default_exam, courses=courses, mode="add")


@exams_bp.route("/<int:exam_id>/edit", methods=["GET", "POST"])
@login_required
def edit(exam_id):
    exam = fetch_one("SELECT * FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        flash("Examination not found.", "warning")
        return redirect(url_for("exams.index"))

    courses = fetch_all("SELECT id, course_code, course_name FROM courses ORDER BY course_code")
    if request.method == "POST":
        data, errors = _validate_exam_form(request.form)
        data["id"] = exam_id
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("exams/form.html", exam=data, courses=courses, mode="edit"), 400

        with get_db_cursor(dictionary=True, commit=True) as cursor:
            cursor.execute(
                """
                UPDATE exams
                SET exam_name = %s, course_id = %s, exam_date = %s,
                    max_marks = %s, passing_marks = %s, exam_type = %s
                WHERE id = %s
                """,
                (
                    data["exam_name"],
                    data["course_id"],
                    data["exam_date"],
                    data["max_marks"],
                    data["passing_marks"],
                    data["exam_type"],
                    exam_id,
                ),
            )
            # Recalculate grades on existing results if thresholds changed
            cursor.execute("SELECT id, marks_obtained FROM results WHERE exam_id = %s", (exam_id,))
            existing_results = cursor.fetchall()
            for r in existing_results:
                grade, status = calculate_grade(float(r["marks_obtained"]), data["max_marks"], data["passing_marks"])
                cursor.execute(
                    "UPDATE results SET grade = %s, status = %s WHERE id = %s",
                    (grade, status, r["id"]),
                )

        flash(f"Examination '{data['exam_name']}' updated.", "success")
        return redirect(url_for("exams.index"))

    exam["exam_date"] = exam["exam_date"].isoformat() if exam.get("exam_date") else ""
    return render_template("exams/form.html", exam=exam, courses=courses, mode="edit")


@exams_bp.route("/<int:exam_id>/delete", methods=["POST"])
@login_required
def delete(exam_id):
    exam = fetch_one("SELECT exam_name FROM exams WHERE id = %s", (exam_id,))
    if not exam:
        flash("Examination not found.", "warning")
        return redirect(url_for("exams.index"))

    execute_query("DELETE FROM exams WHERE id = %s", (exam_id,))
    flash(f"Examination '{exam['exam_name']}' deleted.", "success")
    return redirect(url_for("exams.index"))


@exams_bp.route("/<int:exam_id>/marks", methods=["GET", "POST"])
@login_required
def marks(exam_id):
    exam = fetch_one(
        """
        SELECT e.*, c.course_code, c.course_name
        FROM exams e JOIN courses c ON e.course_id = c.id
        WHERE e.id = %s
        """,
        (exam_id,),
    )
    if not exam:
        flash("Examination not found.", "warning")
        return redirect(url_for("exams.index"))

    enrolled_students = fetch_all(
        """
        SELECT s.id, s.student_code, s.full_name, s.department,
               r.marks_obtained, r.grade, r.status, r.remarks
        FROM student_courses sc
        JOIN students s ON sc.student_id = s.id
        LEFT JOIN results r ON r.exam_id = %s AND r.student_id = s.id
        WHERE sc.course_id = %s
        ORDER BY s.student_code
        """,
        (exam_id, exam["course_id"]),
    )

    if request.method == "POST":
        max_marks = float(exam["max_marks"])
        passing_marks = float(exam["passing_marks"])
        rows_to_save = []
        validation_errors = []

        for stu in enrolled_students:
            sid = stu["id"]
            raw_marks = request.form.get(f"marks_{sid}", "").strip()
            if raw_marks == "":
                continue
            val = parse_float(raw_marks, min_val=0.0, max_val=max_marks)
            if val is None:
                validation_errors.append(
                    f"Marks for {stu['full_name']} ({stu['student_code']}) must be between 0 and {max_marks:g}."
                )
                continue
            grade, status = calculate_grade(val, max_marks, passing_marks)
            remarks = request.form.get(f"remarks_{sid}", "").strip()[:255] or None
            rows_to_save.append((exam_id, sid, val, grade, status, remarks))

        if validation_errors:
            for err in validation_errors:
                flash(err, "danger")
            return render_template("exams/marks.html", exam=exam, students=enrolled_students), 400

        if not rows_to_save:
            flash("Enter marks for at least one student before saving.", "warning")
            return redirect(url_for("exams.marks", exam_id=exam_id))

        with get_db_cursor(commit=True) as cursor:
            cursor.executemany(
                """
                INSERT INTO results (exam_id, student_id, marks_obtained, grade, status, remarks)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    marks_obtained = VALUES(marks_obtained),
                    grade = VALUES(grade),
                    status = VALUES(status),
                    remarks = VALUES(remarks)
                """,
                rows_to_save,
            )

        flash(f"Saved marks and computed grades for {len(rows_to_save)} student(s).", "success")
        return redirect(url_for("exams.results", exam_id=exam_id))

    return render_template("exams/marks.html", exam=exam, students=enrolled_students)


@exams_bp.route("/<int:exam_id>/results")
@login_required
def results(exam_id):
    exam = fetch_one(
        """
        SELECT e.*, c.course_code, c.course_name
        FROM exams e JOIN courses c ON e.course_id = c.id
        WHERE e.id = %s
        """,
        (exam_id,),
    )
    if not exam:
        flash("Examination not found.", "warning")
        return redirect(url_for("exams.index"))

    result_rows = fetch_all(
        """
        SELECT r.*, s.student_code, s.full_name, s.department,
               ROUND((r.marks_obtained / %s) * 100, 1) AS percentage
        FROM results r
        JOIN students s ON r.student_id = s.id
        WHERE r.exam_id = %s
        ORDER BY r.marks_obtained DESC, s.student_code
        """,
        (float(exam["max_marks"]), exam_id),
    )

    total_students = len(result_rows)
    passed = sum(1 for r in result_rows if r["status"] == "Pass")
    avg_marks = round(sum(float(r["marks_obtained"]) for r in result_rows) / total_students, 1) if total_students else 0.0
    highest = max((float(r["marks_obtained"]) for r in result_rows), default=0.0)
    pass_rate = round((passed / total_students) * 100, 1) if total_students else 0.0

    stats = {
        "total": total_students,
        "passed": passed,
        "failed": total_students - passed,
        "avg_marks": avg_marks,
        "highest": highest,
        "pass_rate": pass_rate,
    }

    return render_template("exams/results.html", exam=exam, results=result_rows, stats=stats)


@exams_bp.route("/results")
@login_required
def all_results():
    exam_id = request.args.get("exam_id", type=int)
    student_id = request.args.get("student_id", type=int)
    grade = request.args.get("grade", "").strip()

    exams_list = fetch_all(
        "SELECT e.id, e.exam_name, c.course_code FROM exams e JOIN courses c ON e.course_id = c.id ORDER BY e.exam_date DESC"
    )
    students_list = fetch_all("SELECT id, student_code, full_name FROM students ORDER BY student_code")

    query = """
        SELECT r.*, e.exam_name, e.exam_date, e.max_marks, e.passing_marks, e.exam_type,
               c.course_code, c.course_name,
               s.student_code, s.full_name,
               ROUND((r.marks_obtained / e.max_marks) * 100, 1) AS percentage
        FROM results r
        JOIN exams e ON r.exam_id = e.id
        JOIN courses c ON e.course_id = c.id
        JOIN students s ON r.student_id = s.id
        WHERE 1=1
    """
    params = []
    if exam_id:
        query += " AND r.exam_id = %s"
        params.append(exam_id)
    if student_id:
        query += " AND r.student_id = %s"
        params.append(student_id)
    if grade:
        query += " AND r.grade = %s"
        params.append(grade)

    query += " ORDER BY e.exam_date DESC, r.marks_obtained DESC"
    results_rows = fetch_all(query, tuple(params))

    return render_template(
        "exams/all_results.html",
        results=results_rows,
        exams=exams_list,
        students=students_list,
        selected_exam_id=exam_id,
        selected_student_id=student_id,
        selected_grade=grade,
    )
