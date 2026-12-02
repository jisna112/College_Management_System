-- ============================================================================
-- College Management System - MySQL Schema & Sample Data
-- ============================================================================

CREATE DATABASE IF NOT EXISTS college_management_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE college_management_db;

-- Drop in reverse dependency order for clean re-initialization
DROP TABLE IF EXISTS fee_payments;
DROP TABLE IF EXISTS fees;
DROP TABLE IF EXISTS results;
DROP TABLE IF EXISTS exams;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS student_courses;
DROP TABLE IF EXISTS courses;
DROP TABLE IF EXISTS faculty;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS users;

-- 1. Admin / Staff Users
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'staff') NOT NULL DEFAULT 'admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Students
CREATE TABLE students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_code VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(25) NOT NULL,
    address TEXT NOT NULL,
    department VARCHAR(100) NOT NULL,
    semester TINYINT NOT NULL DEFAULT 1,
    enrollment_date DATE NOT NULL,
    status ENUM('Active', 'Inactive', 'Graduated') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_students_dept (department),
    INDEX idx_students_status (status)
) ENGINE=InnoDB;

-- 3. Faculty
CREATE TABLE faculty (
    id INT AUTO_INCREMENT PRIMARY KEY,
    faculty_code VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(25) NOT NULL,
    department VARCHAR(100) NOT NULL,
    designation VARCHAR(100) NOT NULL,
    qualification VARCHAR(120) NOT NULL,
    hire_date DATE NOT NULL,
    status ENUM('Active', 'On Leave', 'Inactive') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_faculty_dept (department)
) ENGINE=InnoDB;

-- 4. Courses
CREATE TABLE courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_code VARCHAR(20) NOT NULL UNIQUE,
    course_name VARCHAR(150) NOT NULL,
    department VARCHAR(100) NOT NULL,
    credits TINYINT NOT NULL DEFAULT 3,
    semester TINYINT NOT NULL DEFAULT 1,
    faculty_id INT NULL,
    description TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_courses_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty(id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    INDEX idx_courses_dept (department)
) ENGINE=InnoDB;

-- 5. Student Course Enrollments
CREATE TABLE student_courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_course (student_id, course_id),
    CONSTRAINT fk_sc_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_sc_course
        FOREIGN KEY (course_id) REFERENCES courses(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 6. Daily Attendance
CREATE TABLE attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    course_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    status ENUM('Present', 'Absent', 'Late') NOT NULL DEFAULT 'Present',
    remarks VARCHAR(255) NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_attendance_daily (student_id, course_id, attendance_date),
    CONSTRAINT fk_att_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_att_course
        FOREIGN KEY (course_id) REFERENCES courses(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    INDEX idx_att_date (attendance_date)
) ENGINE=InnoDB;

-- 7. Examinations
CREATE TABLE exams (
    id INT AUTO_INCREMENT PRIMARY KEY,
    exam_name VARCHAR(150) NOT NULL,
    course_id INT NOT NULL,
    exam_date DATE NOT NULL,
    max_marks DECIMAL(6,2) NOT NULL DEFAULT 100.00,
    passing_marks DECIMAL(6,2) NOT NULL DEFAULT 40.00,
    exam_type ENUM('Midterm', 'Final', 'Quiz', 'Practical') NOT NULL DEFAULT 'Final',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_exams_course
        FOREIGN KEY (course_id) REFERENCES courses(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 8. Examination Results
CREATE TABLE results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    exam_id INT NOT NULL,
    student_id INT NOT NULL,
    marks_obtained DECIMAL(6,2) NOT NULL,
    grade VARCHAR(5) NOT NULL,
    status ENUM('Pass', 'Fail') NOT NULL,
    remarks VARCHAR(255) NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_exam_student (exam_id, student_id),
    CONSTRAINT fk_results_exam
        FOREIGN KEY (exam_id) REFERENCES exams(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_results_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 9. Student Fees
CREATE TABLE fees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    fee_title VARCHAR(150) NOT NULL,
    academic_term VARCHAR(60) NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    paid_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    due_date DATE NOT NULL,
    status ENUM('Paid', 'Partial', 'Pending') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fees_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    INDEX idx_fees_status (status)
) ENGINE=InnoDB;

-- 10. Fee Payments History
CREATE TABLE fee_payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fee_id INT NOT NULL,
    student_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_date DATE NOT NULL,
    payment_method ENUM('Cash', 'Card', 'Bank Transfer', 'UPI', 'Cheque') NOT NULL DEFAULT 'Bank Transfer',
    reference_no VARCHAR(80) NULL,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fp_fee
        FOREIGN KEY (fee_id) REFERENCES fees(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_fp_student
        FOREIGN KEY (student_id) REFERENCES students(id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================================
-- Sample Seed Data
-- ============================================================================

-- Admin account is created by init_db.py using ADMIN_USERNAME / ADMIN_PASSWORD from .env

INSERT INTO faculty (faculty_code, full_name, email, phone, department, designation, qualification, hire_date, status) VALUES
('FAC2026001', 'Dr. Alan Vance', 'alan.vance@college.edu', '+1-555-0101', 'Computer Science', 'Professor', 'Ph.D. in Computer Science', '2018-08-15', 'Active'),
('FAC2026002', 'Prof. Sarah Jenkins', 'sarah.jenkins@college.edu', '+1-555-0102', 'Information Technology', 'Associate Professor', 'M.Tech in Software Engineering', '2020-01-10', 'Active'),
('FAC2026003', 'Dr. Rajesh Nair', 'rajesh.nair@college.edu', '+1-555-0103', 'Electronics', 'Professor', 'Ph.D. in Embedded Systems', '2017-07-01', 'Active'),
('FAC2026004', 'Dr. Emily Carter', 'emily.carter@college.edu', '+1-555-0104', 'Business Administration', 'Assistant Professor', 'Ph.D. in Finance', '2021-09-01', 'Active'),
('FAC2026005', 'Prof. Marcus Reid', 'marcus.reid@college.edu', '+1-555-0105', 'Mechanical Engineering', 'Associate Professor', 'M.E. in Thermal Engineering', '2019-06-20', 'On Leave');

INSERT INTO students (student_code, full_name, email, phone, address, department, semester, enrollment_date, status) VALUES
('STU2026001', 'Aarav Sharma', 'aarav.sharma@student.college.edu', '+1-555-0201', '42 Oakridge Ave, North Campus', 'Computer Science', 4, '2024-08-01', 'Active'),
('STU2026002', 'Priya Patel', 'priya.patel@student.college.edu', '+1-555-0202', '18 Maple Street, Westview', 'Computer Science', 4, '2024-08-01', 'Active'),
('STU2026003', 'Liam OConnor', 'liam.oconnor@student.college.edu', '+1-555-0203', '77 Pine Lane, Eastside', 'Information Technology', 2, '2025-08-01', 'Active'),
('STU2026004', 'Sophia Chen', 'sophia.chen@student.college.edu', '+1-555-0204', '90 Riverbend Rd, Central City', 'Electronics', 6, '2023-08-01', 'Active'),
('STU2026005', 'Noah Williams', 'noah.williams@student.college.edu', '+1-555-0205', '15 Cedar Court, South Park', 'Business Administration', 2, '2025-08-01', 'Active'),
('STU2026006', 'Maya Verma', 'maya.verma@student.college.edu', '+1-555-0206', '304 Lakeview Blvd, Apt 12', 'Computer Science', 4, '2024-08-01', 'Active'),
('STU2026007', 'Ethan Brooks', 'ethan.brooks@student.college.edu', '+1-555-0207', '61 Highland Drive', 'Mechanical Engineering', 6, '2023-08-01', 'Active'),
('STU2026008', 'Zara Khan', 'zara.khan@student.college.edu', '+1-555-0208', '23 Sunset Terrace', 'Information Technology', 2, '2025-08-01', 'Active');

INSERT INTO courses (course_code, course_name, department, credits, semester, faculty_id, description) VALUES
('CS401', 'Database Management Systems', 'Computer Science', 4, 4, 1, 'Relational modeling, SQL, normalization, indexing, and transaction management.'),
('CS402', 'Web Application Engineering', 'Computer Science', 4, 4, 1, 'Full-stack web architectures, REST APIs, security, and responsive interfaces.'),
('IT201', 'Data Structures & Algorithms', 'Information Technology', 4, 2, 2, 'Linear and non-linear data structures, sorting, searching, and graph algorithms.'),
('EC601', 'Microcontrollers & IoT', 'Electronics', 3, 6, 3, 'Embedded programming, sensor interfacing, and real-time protocols.'),
('BA201', 'Financial Accounting', 'Business Administration', 3, 2, 4, 'Principles of accounting, balance sheets, and corporate financial analysis.'),
('ME601', 'Applied Thermodynamics', 'Mechanical Engineering', 4, 6, 5, 'Laws of thermodynamics, heat engines, and refrigeration cycles.');

INSERT INTO student_courses (student_id, course_id) VALUES
(1, 1), (1, 2),
(2, 1), (2, 2),
(6, 1), (6, 2),
(3, 3), (8, 3),
(4, 4),
(5, 5),
(7, 6);

INSERT INTO attendance (student_id, course_id, attendance_date, status, remarks) VALUES
(1, 1, '2026-11-25', 'Present', NULL),
(2, 1, '2026-11-25', 'Present', NULL),
(6, 1, '2026-11-25', 'Absent', 'Medical leave'),
(1, 1, '2026-11-26', 'Present', NULL),
(2, 1, '2026-11-26', 'Late', 'Arrived 10 mins late'),
(6, 1, '2026-11-26', 'Present', NULL),
(1, 2, '2026-11-27', 'Present', NULL),
(2, 2, '2026-11-27', 'Present', NULL),
(6, 2, '2026-11-27', 'Present', NULL),
(3, 3, '2026-11-27', 'Present', NULL),
(8, 3, '2026-11-27', 'Absent', NULL),
(4, 4, '2026-11-27', 'Present', NULL),
(5, 5, '2026-11-27', 'Present', NULL);

INSERT INTO exams (exam_name, course_id, exam_date, max_marks, passing_marks, exam_type) VALUES
('DBMS Midterm Examination', 1, '2026-10-15', 100.00, 40.00, 'Midterm'),
('Web Engineering Practical', 2, '2026-11-05', 50.00, 20.00, 'Practical'),
('Data Structures Midterm', 3, '2026-10-18', 100.00, 40.00, 'Midterm'),
('Microcontrollers Assessment', 4, '2026-11-12', 100.00, 40.00, 'Quiz');

INSERT INTO results (exam_id, student_id, marks_obtained, grade, status, remarks) VALUES
(1, 1, 91.00, 'A+', 'Pass', 'Excellent SQL optimization'),
(1, 2, 84.50, 'A', 'Pass', 'Strong conceptual clarity'),
(1, 6, 72.00, 'B+', 'Pass', 'Good performance'),
(2, 1, 46.00, 'A+', 'Pass', 'Clean full-stack project'),
(2, 2, 41.00, 'A', 'Pass', 'Well-structured UI'),
(3, 3, 68.00, 'B', 'Pass', 'Steady progress'),
(3, 8, 34.00, 'F', 'Fail', 'Needs retest on trees and graphs'),
(4, 4, 88.00, 'A', 'Pass', 'Great lab demonstration');

INSERT INTO fees (student_id, fee_title, academic_term, total_amount, paid_amount, due_date, status) VALUES
(1, 'Semester 4 Tuition Fee', 'Fall 2026', 2500.00, 2500.00, '2026-09-15', 'Paid'),
(2, 'Semester 4 Tuition Fee', 'Fall 2026', 2500.00, 1500.00, '2026-09-15', 'Partial'),
(3, 'Semester 2 Tuition Fee', 'Fall 2026', 2300.00, 0.00, '2026-09-20', 'Pending'),
(4, 'Semester 6 Tuition & Lab Fee', 'Fall 2026', 2800.00, 2800.00, '2026-09-15', 'Paid'),
(5, 'Semester 2 Tuition Fee', 'Fall 2026', 2200.00, 1000.00, '2026-09-25', 'Partial'),
(6, 'Semester 4 Tuition Fee', 'Fall 2026', 2500.00, 2500.00, '2026-09-15', 'Paid'),
(7, 'Semester 6 Tuition & Workshop Fee', 'Fall 2026', 2750.00, 0.00, '2026-10-01', 'Pending'),
(8, 'Semester 2 Tuition Fee', 'Fall 2026', 2300.00, 1200.00, '2026-09-20', 'Partial');

INSERT INTO fee_payments (fee_id, student_id, amount, payment_date, payment_method, reference_no, notes) VALUES
(1, 1, 2500.00, '2026-08-28', 'Bank Transfer', 'TXN-2026-8801', 'Full semester tuition'),
(2, 2, 1500.00, '2026-09-02', 'UPI', 'UPI-2026-4412', 'First installment'),
(4, 4, 2800.00, '2026-08-30', 'Card', 'CARD-2026-1920', 'Paid in full'),
(5, 5, 1000.00, '2026-09-10', 'Cash', 'RCPT-2026-0115', 'Initial deposit'),
(6, 6, 2500.00, '2026-09-01', 'Bank Transfer', 'TXN-2026-8854', 'Full payment'),
(8, 8, 1200.00, '2026-09-12', 'UPI', 'UPI-2026-4908', 'First installment');
