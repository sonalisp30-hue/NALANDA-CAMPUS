-- Cloud-Based Student Management System: database design (section 3 of the report)
-- Tables: course, student, subject, enrollment, marks, attendance, administrator, faculty, user_login,
--         contact_message, registration_request
-- Needs MySQL 8.0.16+ (CHECK constraints are enforced from that version).

CREATE DATABASE IF NOT EXISTS student_mgmt;
USE student_mgmt;

CREATE TABLE IF NOT EXISTS course (
    course_id       VARCHAR(10) PRIMARY KEY,
    course_name     VARCHAR(50) NOT NULL,
    department      VARCHAR(40) NOT NULL,
    duration_years  INT NOT NULL,
    total_semesters INT NOT NULL
);

CREATE TABLE IF NOT EXISTS student (
    student_id     VARCHAR(10) PRIMARY KEY,
    first_name     VARCHAR(30) NOT NULL,
    last_name      VARCHAR(30) NOT NULL,
    email          VARCHAR(60) NOT NULL UNIQUE,
    phone          CHAR(10) NOT NULL,
    date_of_birth  DATE NOT NULL,
    gender         CHAR(1) NOT NULL,
    address        VARCHAR(100) NOT NULL,
    city           VARCHAR(30) NOT NULL,
    admission_date DATE NOT NULL,
    course_id      VARCHAR(10) NOT NULL,
    semester       INT NOT NULL,
    CONSTRAINT chk_gender CHECK (gender IN ('M','F','O')),
    FOREIGN KEY (course_id) REFERENCES course(course_id)
);

CREATE TABLE IF NOT EXISTS subject (
    subject_id   VARCHAR(10) PRIMARY KEY,
    subject_name VARCHAR(50) NOT NULL,
    course_id    VARCHAR(10) NOT NULL,
    semester     INT NOT NULL,
    credits      INT NOT NULL,
    subject_type VARCHAR(15) NOT NULL,
    CONSTRAINT chk_credits CHECK (credits > 0),
    FOREIGN KEY (course_id) REFERENCES course(course_id)
);

CREATE TABLE IF NOT EXISTS enrollment (
    enrollment_id   INT AUTO_INCREMENT PRIMARY KEY,
    student_id      VARCHAR(10) NOT NULL,
    subject_id      VARCHAR(10) NOT NULL,
    semester        INT NOT NULL,
    enrollment_date DATE NOT NULL,
    UNIQUE KEY one_per_subject (student_id, subject_id),
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subject(subject_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS marks (
    mark_id        INT AUTO_INCREMENT PRIMARY KEY,
    student_id     VARCHAR(10) NOT NULL,
    subject_id     VARCHAR(10) NOT NULL,
    internal_marks DECIMAL(5,2) NOT NULL,
    external_marks DECIMAL(5,2) NOT NULL,
    total_marks    DECIMAL(5,2) NOT NULL,
    grade          CHAR(2) NOT NULL,
    UNIQUE KEY one_per_subject (student_id, subject_id),
    CONSTRAINT chk_internal CHECK (internal_marks BETWEEN 0 AND 40),
    CONSTRAINT chk_external CHECK (external_marks BETWEEN 0 AND 60),
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subject(subject_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS attendance (
    attendance_id   INT AUTO_INCREMENT PRIMARY KEY,
    student_id      VARCHAR(10) NOT NULL,
    subject_id      VARCHAR(10) NOT NULL,
    attendance_date DATE NOT NULL,
    status          CHAR(1) NOT NULL,
    remarks         VARCHAR(50) NULL,
    UNIQUE KEY one_per_day (student_id, subject_id, attendance_date),
    CONSTRAINT chk_status CHECK (status IN ('P','A')),
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subject(subject_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS administrator (
    admin_id   VARCHAR(10) PRIMARY KEY,
    admin_name VARCHAR(50) NOT NULL,
    email      VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS faculty (
    faculty_id VARCHAR(10) PRIMARY KEY,
    first_name VARCHAR(30) NOT NULL,
    last_name  VARCHAR(30) NOT NULL,
    email      VARCHAR(60) NOT NULL UNIQUE,
    phone      CHAR(10) NOT NULL,
    department VARCHAR(40) NOT NULL
);

CREATE TABLE IF NOT EXISTS user_login (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(30) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role          VARCHAR(15) NOT NULL,
    student_id    VARCHAR(10) NULL,
    admin_id      VARCHAR(10) NULL,
    faculty_id    VARCHAR(10) NULL,
    last_login    DATETIME NULL,
    CONSTRAINT chk_role CHECK (role IN ('admin','student','faculty')),
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES administrator(admin_id) ON DELETE CASCADE,
    CONSTRAINT fk_login_faculty FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id) ON DELETE CASCADE
);

-- Sign-up requests wait here until the administrator approves or rejects them.
CREATE TABLE IF NOT EXISTS registration_request (
    request_id    INT AUTO_INCREMENT PRIMARY KEY,
    role          VARCHAR(10) NOT NULL,
    first_name    VARCHAR(30) NOT NULL,
    last_name     VARCHAR(30) NOT NULL,
    email         VARCHAR(60) NOT NULL,
    phone         CHAR(10) NOT NULL,
    date_of_birth DATE NULL,
    gender        CHAR(1) NULL,
    address       VARCHAR(100) NULL,
    city          VARCHAR(30) NULL,
    course_id     VARCHAR(10) NULL,
    semester      INT NULL,
    department    VARCHAR(40) NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS contact_message (
    message_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(60) NOT NULL,
    email      VARCHAR(60) NOT NULL,
    subject    VARCHAR(100) NOT NULL,
    message    VARCHAR(1000) NOT NULL,
    created_at DATETIME NOT NULL
);
