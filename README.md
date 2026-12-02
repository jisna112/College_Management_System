# EduPulse College Management System

A full-stack **College Management System** built with **Python Flask**, **MySQL**, **Bootstrap 5**, **HTML/CSS/JavaScript**, and **Chart.js**. Designed with a clean, mobile-friendly blue-and-white admin dashboard, parameterized SQL queries, secure password hashing, and CSRF protection.

---

## Features

1. **Admin Authentication & Dashboard**
   - Secure login/logout with Werkzeug password hashing (`pbkdf2:sha256` / `scrypt`) and CSRF protection on all POST requests.
   - Admin profile & password update page.
   - Real-time KPI cards (Students, Faculty, Courses & Attendance %, Pending Fees) and interactive Chart.js visualizations.
2. **Student Management**
   - Full CRUD (Add, Edit, Delete, Detailed Student Profile view).
   - Search by Student ID, name, email, or phone; filter by department and status.
   - Student profile displays enrolled courses, attendance breakdown, exam results, and fee invoices.
3. **Faculty Management**
   - Full CRUD for faculty members (ID, name, email, phone, department, designation, qualification, hire date, status).
   - Assign/unassign courses directly from the faculty form.
4. **Course Management**
   - Full CRUD for courses with credits, semester, and description.
   - Dedicated course assignment screen to assign a faculty instructor and enroll/unenroll students.
5. **Attendance Management**
   - Mark daily attendance (`Present`, `Late`, `Absent` + remarks) per course and date, with bulk quick-mark buttons.
   - Attendance reports with per-student/per-course attendance percentage calculations and daily log history.
6. **Examination & Results**
   - Create/edit/delete examinations (`Midterm`, `Final`, `Quiz`, `Practical`) with custom max and passing marks.
   - Enter student marks with automatic grade calculation (`A+`, `A`, `B+`, `B`, `C`, `D`, `F`) and Pass/Fail status.
   - Exam result analytics (Pass Rate %, Average Score, Highest Score) and filterable Results & Grades directory.
7. **Fee Management**
   - Create/edit/delete student fee invoices.
   - Record partial or full payments (`Cash`, `Card`, `Bank Transfer`, `UPI`, `Cheque`) with automatic status updates (`Pending` -> `Partial` -> `Paid`).
   - Summary dashboard and complete chronological Payment History ledger.

---

## Project Structure

```text
College_Management_System/
├── app.py                  # Flask application factory & CSRF/error handlers
├── config.py               # Environment-based configuration
├── db.py                   # MySQL connection pool & parameterized query helpers
├── init_db.py              # Script to initialize MySQL DB, tables & sample data
├── schema.sql              # Complete MySQL schema & sample seed data
├── requirements.txt        # Python dependencies
├── .env.example            # Sample environment configuration
├── routes/                 # Modular Flask Blueprints
│   ├── auth.py
│   ├── dashboard.py
│   ├── students.py
│   ├── faculty.py
│   ├── courses.py
│   ├── attendance.py
│   ├── exams.py
│   └── fees.py
├── utils/
│   ├── decorators.py       # @login_required route guard
│   └── validators.py       # Input validators & grade calculator
├── static/
│   ├── css/style.css       # Professional blue & white theme
│   └── js/main.js          # Validation, delete modal, attendance helpers
└── templates/              # Responsive Bootstrap 5 Jinja2 templates
```

---

## Database Setup Instructions (MySQL)

1. **Install & Start MySQL Server**
   - If using **XAMPP**: Open the **XAMPP Control Panel** and click **Start** next to **MySQL** (port `3306`).
   - Or install **MySQL Community Server** / **MySQL Workbench** and ensure the MySQL service is running on `127.0.0.1:3306`.

2. **Configure Environment & Database Credentials**
   - Copy `.env.example` to `.env` (which is excluded by `.gitignore` and never committed):
     ```powershell
     Copy-Item .env.example .env
     ```
   - Update `SECRET_KEY`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST`, `MYSQL_PORT`, and `ADMIN_PASSWORD` inside `.env`.

3. **Initialize the Database & Sample Data**
   - Option A (Recommended — creates the database, tables, sample data, and hashes the initial admin user):
     ```powershell
     python init_db.py
     ```
     *(If `ADMIN_PASSWORD` is left blank in `.env`, `init_db.py` generates a random one-time password and prints it once in the terminal.)*
   - Option B (Manual SQL import via MySQL CLI or phpMyAdmin):
     - Import `schema.sql` into MySQL (`mysql -u root -p < schema.sql`), then run `python init_db.py` to create the hashed admin account.

---

## How to Run the Project in VS Code (Step by Step)

1. **Open the Project in VS Code**
   - Launch **VS Code**.
   - Click **File -> Open Folder...** and select `d:\College_Management_System`.

2. **Open the Integrated Terminal**
   - Press ``Ctrl + ` `` (or go to **Terminal -> New Terminal**).

3. **Create and Activate a Python Virtual Environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.)*

4. **Select the Virtual Environment Interpreter in VS Code**
   - Press `Ctrl + Shift + P`, type **Python: Select Interpreter**, and choose `.\.venv\Scripts\python.exe`.

5. **Install Dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

6. **Start MySQL and Initialize the Database**
   - Ensure MySQL is running (e.g., via XAMPP Control Panel -> Start MySQL).
   - Run:
     ```powershell
     python init_db.py
     ```

7. **Run the Flask Application**
   ```powershell
   python app.py
   ```
   - Open your browser and navigate to: **http://127.0.0.1:5000**
   - Sign in with your configured admin username and password.
