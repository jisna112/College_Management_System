import re
from datetime import datetime

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")

DEPARTMENTS = [
    "Computer Science",
    "Information Technology",
    "Electronics",
    "Mechanical Engineering",
    "Civil Engineering",
    "Business Administration",
    "Mathematics",
]


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def is_valid_phone(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone.strip()))


def parse_date(value: str):
    """Parse YYYY-MM-DD string into a date object or return None."""
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_int(value, min_val=None, max_val=None):
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    if min_val is not None and num < min_val:
        return None
    if max_val is not None and num > max_val:
        return None
    return num


def parse_float(value, min_val=None, max_val=None):
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if min_val is not None and num < min_val:
        return None
    if max_val is not None and num > max_val:
        return None
    return num


def calculate_grade(marks: float, max_marks: float, passing_marks: float):
    """Return (grade, status) computed from percentage and passing threshold."""
    if max_marks <= 0:
        return "F", "Fail"
    pct = (marks / max_marks) * 100.0
    status = "Pass" if marks >= passing_marks else "Fail"

    if status == "Fail":
        return "F", "Fail"
    if pct >= 90:
        return "A+", "Pass"
    if pct >= 80:
        return "A", "Pass"
    if pct >= 70:
        return "B+", "Pass"
    if pct >= 60:
        return "B", "Pass"
    if pct >= 50:
        return "C", "Pass"
    return "D", "Pass"
