"""Nalanda Campus - Cloud-Based Student Management System (Flask + MySQL).

Roles (from the use case diagram): Administrator and Student.
Tables (from the database design): course, student, subject, enrollment,
marks, attendance, administrator, user_login.
"""
import csv
import io
import json
import math
import os
import re
import secrets
import time
import urllib.request
import zipfile
from datetime import date, datetime, timedelta
from functools import wraps

import mysql.connector
from flask import (Flask, Response, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from content import EVENTS, PAGES, TILES
from seed_data import CATALOG, subjects_of

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.permanent_session_lifetime = timedelta(days=30)   # how long "Remember me" keeps you signed in
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

DB = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "student_mgmt"),
)
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- database
def q(sql, args=(), one=False, write=False):
    """Run one parameterised query and return rows (or the new row id)."""
    conn = mysql.connector.connect(**DB)
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        if write:
            conn.commit()
            return cur.lastrowid
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        cur.close()
        conn.close()


def seed_catalog():
    """Add the sample programmes (BBA, BCA, B.Com., B.Sc. IT and the rest of B.Sc. CS) when they are missing."""
    for course in CATALOG:
        if not q("SELECT 1 AS x FROM course WHERE course_id=%s", (course[0],), one=True):
            q("INSERT INTO course VALUES (%s,%s,%s,%s,%s)", course[:5], write=True)
        first = next(subjects_of(course), None)
        if first and not q("SELECT 1 AS x FROM subject WHERE subject_id=%s", (first[0],), one=True):
            for row in subjects_of(course):
                q("INSERT IGNORE INTO subject VALUES (%s,%s,%s,%s,%s,%s)", row, write=True)


def migrate():
    """Bring a database made by an older version up to date (adds faculty logins). Safe to run every time."""
    name = DB["database"]
    has_col = q("""SELECT COUNT(*) AS n FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA=%s AND TABLE_NAME='user_login' AND COLUMN_NAME='faculty_id'""", (name,), one=True)["n"]
    if not has_col:
        q("ALTER TABLE user_login ADD COLUMN faculty_id VARCHAR(10) NULL", write=True)
        q("ALTER TABLE user_login ADD CONSTRAINT fk_login_faculty FOREIGN KEY (faculty_id) "
          "REFERENCES faculty(faculty_id) ON DELETE CASCADE", write=True)
    rule = q("""SELECT CHECK_CLAUSE AS c FROM information_schema.CHECK_CONSTRAINTS
                WHERE CONSTRAINT_SCHEMA=%s AND CONSTRAINT_NAME='chk_role'""", (name,), one=True)
    if rule and "faculty" not in rule["c"]:
        q("ALTER TABLE user_login DROP CHECK chk_role", write=True)
        q("ALTER TABLE user_login ADD CONSTRAINT chk_role CHECK (role IN ('admin','student','faculty'))", write=True)


def init_db():
    """Create the database, the tables from schema.sql and starter data."""
    boot = {k: v for k, v in DB.items() if k != "database"}
    conn = mysql.connector.connect(**boot)
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB['database']}`")
    cur.close()
    conn.close()

    with open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as fh:
        lines = [ln for ln in fh.read().splitlines() if not ln.strip().startswith("--")]
    for stmt in "\n".join(lines).split(";"):
        if stmt.strip().upper().startswith("CREATE TABLE"):
            q(stmt, write=True)

    migrate()

    if not q("SELECT course_id FROM course", one=True):
        q("INSERT INTO course VALUES ('C01','B.Sc. Computer Science','Computer Science',3,6)", write=True)
        for sid, name in [("SUB01", "Cloud Computing"), ("SUB02", "Database Management"),
                          ("SUB03", "Java Programming"), ("SUB04", "Computer Networks"),
                          ("SUB05", "Software Engineering")]:
            q("INSERT INTO subject VALUES (%s,%s,'C01',4,4,'Theory')", (sid, name), write=True)
    seed_catalog()
    if not q("SELECT admin_id FROM administrator", one=True):
        q("INSERT INTO administrator VALUES ('A001','Administrator','admin@example.com')", write=True)
        q("INSERT INTO user_login (username,password_hash,role,admin_id) VALUES (%s,%s,'admin','A001')",
          ("admin", generate_password_hash("admin123")), write=True)
    if not q("SELECT faculty_id FROM faculty", one=True):
        q("INSERT INTO faculty VALUES ('F1001','Anita','Kulkarni','anita.kulkarni@nalandacampus.example','9800000010','Computer Science')", write=True)
        q("INSERT INTO user_login (username,password_hash,role,faculty_id) VALUES (%s,%s,'faculty','F1001')",
          ("F1001", generate_password_hash("faculty123")), write=True)
    if not q("SELECT student_id FROM student", one=True):
        insert_student(dict(student_id="S1024", first_name="Sonali", last_name="Paramshetty",
                            email="sonali@example.com", phone="9800000001", date_of_birth="2005-06-15",
                            gender="F", address="Main Road", city="Pune", course_id="C01", semester=4),
                       "student123")


# ----------------------------------------------------------------- helpers
def grade_for(total):
    for cut, g in [(90, "A+"), (80, "A"), (70, "B+"), (60, "B"), (50, "C"), (40, "D")]:
        if total >= cut:
            return g
    return "F"


def pct(part, whole):
    return round(100 * float(part) / whole) if whole else None


def insert_student(f, password, password_hash=None):
    """Add a student, their login, and enroll them in their semester's subjects."""
    q("""INSERT INTO student (student_id,first_name,last_name,email,phone,date_of_birth,gender,
         address,city,admission_date,course_id,semester) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
      (f["student_id"], f["first_name"], f["last_name"], f["email"], f["phone"], f["date_of_birth"],
       f["gender"], f["address"], f["city"], date.today(), f["course_id"], f["semester"]), write=True)
    q("INSERT INTO user_login (username,password_hash,role,student_id) VALUES (%s,%s,'student',%s)",
      (f["student_id"], password_hash or generate_password_hash(password), f["student_id"]), write=True)
    for s in q("SELECT subject_id, semester FROM subject WHERE course_id=%s AND semester=%s",
               (f["course_id"], f["semester"])):
        q("INSERT INTO enrollment (student_id,subject_id,semester,enrollment_date) VALUES (%s,%s,%s,%s)",
          (f["student_id"], s["subject_id"], s["semester"], date.today()), write=True)


def validate_student(f, editing=False):
    """Return an error message, or None when the form is valid."""
    if not editing and not re.fullmatch(r"[A-Za-z0-9]{3,10}", f["student_id"]):
        return "Student ID must be 3 to 10 letters or digits."
    if not f["first_name"] or not f["last_name"]:
        return "Enter both first and last name."
    if not re.fullmatch(r"\S+@\S+\.\S+", f["email"]):
        return "Enter a valid email address, like name@example.com."
    if not re.fullmatch(r"\d{10}", f["phone"]):
        return "Phone number must be exactly 10 digits."
    try:
        datetime.strptime(f["date_of_birth"], "%Y-%m-%d")
    except ValueError:
        return "Enter a valid date of birth."
    if f["gender"] not in ("M", "F", "O"):
        return "Choose a gender."
    if not f["address"] or not f["city"]:
        return "Address and city are required."
    return None


def login_required(*roles):
    """Require a signed-in user. With roles, only those roles may open the page."""
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if "uid" not in session:
                return redirect(url_for("login"))
            if roles and session.get("role") not in roles:
                abort(403)
            return fn(*a, **kw)
        return wrapper
    return deco


def all_subjects():
    return q("SELECT subject_id, subject_name, semester FROM subject ORDER BY semester, subject_id")


def pick_subject(arg):
    subs = all_subjects()
    chosen = arg if any(s["subject_id"] == arg for s in subs) else (subs[0]["subject_id"] if subs else None)
    return subs, chosen


def enrolled(subject_id):
    return q("""SELECT st.student_id, st.first_name, st.last_name FROM enrollment e
                JOIN student st ON st.student_id=e.student_id
                WHERE e.subject_id=%s ORDER BY st.student_id""", (subject_id,))


# ------------------------------------------------------------ auth + pages
def campus_image():
    """Use static/campus.(jpg|jpeg|png|webp) if the college added a photo, else the drawn scene."""
    for ext in ("jpg", "jpeg", "png", "webp"):
        if os.path.exists(os.path.join(HERE, "static", "campus." + ext)):
            return "campus." + ext
    return "campus.svg"


@app.route("/")
def home():
    if "uid" not in session:
        return render_template("home.html", campus=campus_image(), tiles=TILES, events=EVENTS, programmes=programmes(),
                               notices=PAGES["notices"]["sections"][0]["rows"][:4])
    return redirect(url_for("overview" if session["role"] in ("admin", "faculty") else "me"))


def find_login(ident):
    """Find an account by username (Student ID, faculty ID, admin) or by the email used at sign-up."""
    u = q("SELECT * FROM user_login WHERE username=%s", (ident,), one=True)
    if u:
        return u
    for table, key in (("student", "student_id"), ("faculty", "faculty_id")):  # fixed names, not user input
        u = q(f"SELECT ul.* FROM user_login ul JOIN {table} t ON t.{key}=ul.{key} WHERE t.email=%s", (ident,), one=True)
        if u:
            return u
    return None


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ident = request.form["username"].strip()
        u = find_login(ident)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            q("UPDATE user_login SET last_login=%s WHERE user_id=%s", (datetime.now(), u["user_id"]), write=True)
            session.clear()
            session.permanent = bool(request.form.get("remember"))  # ticked: stay signed in for 30 days
            session.update(uid=u["user_id"], role=u["role"], sid=u["student_id"])
            return redirect(url_for("home"))
        if q("SELECT 1 AS x FROM registration_request WHERE email=%s", (ident,), one=True):
            flash("Your sign-up is waiting for the administrator’s approval. You can sign in once it is approved.")
        else:
            flash("Wrong username or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ------------------------------------------------------------- admin: home
def summary_rows():
    rows = q("""SELECT st.student_id, st.first_name, st.last_name, st.semester,
        (SELECT COUNT(*) FROM enrollment e WHERE e.student_id=st.student_id) AS subjects,
        (SELECT AVG(total_marks) FROM marks m WHERE m.student_id=st.student_id) AS avg_marks,
        (SELECT SUM(status='P') FROM attendance a WHERE a.student_id=st.student_id) AS present,
        (SELECT COUNT(*) FROM attendance a WHERE a.student_id=st.student_id) AS days
        FROM student st ORDER BY st.student_id""")
    for r in rows:
        r["avg"] = round(float(r["avg_marks"])) if r["avg_marks"] is not None else None
        r["grade"] = grade_for(r["avg"]) if r["avg"] is not None else None
        r["att"] = pct(r["present"] or 0, r["days"])
    return rows


@app.route("/overview")
@login_required("admin", "faculty")
def overview():
    stats = dict(
        students=q("SELECT COUNT(*) AS n FROM student", one=True)["n"],
        subjects=q("SELECT COUNT(*) AS n FROM subject", one=True)["n"],
        avg=q("SELECT ROUND(AVG(total_marks)) AS a FROM marks", one=True)["a"],
        messages=q("SELECT COUNT(*) AS n FROM contact_message", one=True)["n"],
        pending=q("SELECT COUNT(*) AS n FROM registration_request", one=True)["n"],
        today=q("""SELECT ROUND(100*SUM(status='P')/COUNT(*)) AS p FROM attendance
                   WHERE attendance_date=%s""", (date.today(),), one=True)["p"],
    )
    return render_template("overview.html", rows=summary_rows(), stats=stats)


@app.route("/reports")
@login_required("admin")
def reports():
    return render_template("reports.html", rows=summary_rows())


@app.route("/reports.csv")
@login_required("admin")
def reports_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Student ID", "Name", "Semester", "Subjects", "Average marks", "Grade", "Attendance %"])
    for r in summary_rows():
        w.writerow([r["student_id"], f"{r['first_name']} {r['last_name']}", r["semester"], r["subjects"],
                    r["avg"] if r["avg"] is not None else "", r["grade"] or "",
                    r["att"] if r["att"] is not None else ""])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=student_report.csv"})


# ---------------------------------------------------------- admin: students
@app.route("/students")
@login_required("admin")
def students(edit=None):
    term = f"%{request.args.get('q', '').strip()}%"
    rows = q("""SELECT * FROM student WHERE student_id LIKE %s OR first_name LIKE %s OR last_name LIKE %s
                OR city LIKE %s ORDER BY student_id""", (term, term, term, term))
    courses = q("SELECT course_id, course_name FROM course ORDER BY course_id")
    return render_template("students.html", rows=rows, edit=edit, courses=courses,
                           search=request.args.get("q", ""))


def form_values():
    keys = ["student_id", "first_name", "last_name", "email", "phone", "date_of_birth",
            "gender", "address", "city", "course_id"]
    f = {k: request.form.get(k, "").strip() for k in keys}
    f["student_id"] = f["student_id"].upper()
    f["semester"] = int(request.form.get("semester", 1) or 1)
    return f


@app.route("/students/add", methods=["POST"])
@login_required("admin")
def add_student():
    f = form_values()
    problem = validate_student(f)
    if problem:
        flash(problem)
        return redirect(url_for("students"))
    password = request.form.get("password", "").strip() or secrets.token_urlsafe(6)
    try:
        insert_student(f, password)
        flash(f"Added {f['first_name']} {f['last_name']}. Login: {f['student_id']} / {password} "
              "(note it down, it is shown once). Enrolled in this semester's subjects.")
    except mysql.connector.IntegrityError:
        flash(f"Student ID {f['student_id']} or that email already exists.")
    return redirect(url_for("students"))


@app.route("/students/<sid>/edit", methods=["GET", "POST"])
@login_required("admin")
def edit_student(sid):
    s = q("SELECT * FROM student WHERE student_id=%s", (sid,), one=True) or abort(404)
    if request.method == "POST":
        f = form_values()
        f["student_id"] = sid
        problem = validate_student(f, editing=True)
        if problem:
            flash(problem)
            return redirect(url_for("edit_student", sid=sid))
        try:
            q("""UPDATE student SET first_name=%s,last_name=%s,email=%s,phone=%s,date_of_birth=%s,
                 gender=%s,address=%s,city=%s,semester=%s WHERE student_id=%s""",
              (f["first_name"], f["last_name"], f["email"], f["phone"], f["date_of_birth"], f["gender"],
               f["address"], f["city"], f["semester"], sid), write=True)
        except mysql.connector.IntegrityError:
            flash("That email is already used by another student.")
            return redirect(url_for("edit_student", sid=sid))
        if request.form.get("password", "").strip():
            q("UPDATE user_login SET password_hash=%s WHERE student_id=%s",
              (generate_password_hash(request.form["password"].strip()), sid), write=True)
        flash("Student updated.")
        return redirect(url_for("students"))
    return students(edit=s)


@app.route("/students/<sid>/delete", methods=["POST"])
@login_required("admin")
def delete_student(sid):
    q("DELETE FROM student WHERE student_id=%s", (sid,), write=True)
    flash("Student removed along with their enrollments, marks and attendance.")
    return redirect(url_for("students"))


# -------------------------------------------------------- admin: enrollment
@app.route("/enrollment", methods=["GET", "POST"])
@login_required("admin")
def enrollment():
    if request.method == "POST":
        sid, sub = request.form.get("student_id", ""), request.form.get("subject_id", "")
        s = q("SELECT semester FROM subject WHERE subject_id=%s", (sub,), one=True)
        if not s or not q("SELECT student_id FROM student WHERE student_id=%s", (sid,), one=True):
            flash("Choose a student and a subject.")
        elif q("SELECT 1 AS x FROM enrollment WHERE student_id=%s AND subject_id=%s", (sid, sub), one=True):
            flash("That student is already enrolled in this subject.")
        else:
            q("INSERT INTO enrollment (student_id,subject_id,semester,enrollment_date) VALUES (%s,%s,%s,%s)",
              (sid, sub, s["semester"], date.today()), write=True)
            flash("Enrollment added.")
        return redirect(url_for("enrollment"))
    return render_template(
        "enrollment.html", subjects=all_subjects(),
        students=q("SELECT student_id, first_name, last_name FROM student ORDER BY student_id"),
        rows=q("""SELECT e.enrollment_id, st.student_id, st.first_name, st.last_name, su.subject_name,
                  e.semester, e.enrollment_date FROM enrollment e
                  JOIN student st ON st.student_id=e.student_id
                  JOIN subject su ON su.subject_id=e.subject_id
                  ORDER BY st.student_id, su.subject_id"""))


@app.route("/enrollment/<int:eid>/delete", methods=["POST"])
@login_required("admin")
def delete_enrollment(eid):
    row = q("SELECT student_id, subject_id FROM enrollment WHERE enrollment_id=%s", (eid,), one=True)
    if row:  # marks and attendance for a dropped subject go with it
        q("DELETE FROM marks WHERE student_id=%s AND subject_id=%s", (row["student_id"], row["subject_id"]), write=True)
        q("DELETE FROM attendance WHERE student_id=%s AND subject_id=%s", (row["student_id"], row["subject_id"]), write=True)
        q("DELETE FROM enrollment WHERE enrollment_id=%s", (eid,), write=True)
    flash("Enrollment removed.")
    return redirect(url_for("enrollment"))


# ------------------------------------------------------------ admin: marks
@app.route("/marks", methods=["GET", "POST"])
@login_required("admin", "faculty")
def marks():
    subs, sub = pick_subject(request.values.get("subject_id", ""))
    if request.method == "POST":
        saved = 0
        for s in enrolled(sub):
            a = request.form.get(f"i_{s['student_id']}", "").strip()
            b = request.form.get(f"x_{s['student_id']}", "").strip()
            if not a and not b:
                continue
            try:
                i, x = float(a), float(b)
            except ValueError:
                flash(f"Check {s['first_name']}'s marks: both internal and external are required.")
                return redirect(url_for("marks", subject_id=sub))
            if not (0 <= i <= 40 and 0 <= x <= 60):
                flash(f"Check {s['first_name']}'s marks: internal must be 0 to 40 and external 0 to 60.")
                return redirect(url_for("marks", subject_id=sub))
            q("""INSERT INTO marks (student_id,subject_id,internal_marks,external_marks,total_marks,grade)
                 VALUES (%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE internal_marks=VALUES(internal_marks),
                 external_marks=VALUES(external_marks), total_marks=VALUES(total_marks), grade=VALUES(grade)""",
              (s["student_id"], sub, i, x, i + x, grade_for(i + x)), write=True)
            saved += 1
        flash(f"Saved marks for {saved} student(s).")
        return redirect(url_for("marks", subject_id=sub))
    rows = q("""SELECT st.student_id, st.first_name, st.last_name, m.internal_marks, m.external_marks,
                m.total_marks, m.grade FROM enrollment e JOIN student st ON st.student_id=e.student_id
                LEFT JOIN marks m ON m.student_id=e.student_id AND m.subject_id=e.subject_id
                WHERE e.subject_id=%s ORDER BY st.student_id""", (sub,))
    return render_template("marks.html", subjects=subs, current=sub, rows=rows)


# ------------------------------------------------------- admin: attendance
@app.route("/attendance", methods=["GET", "POST"])
@login_required("admin", "faculty")
def attendance():
    subs, sub = pick_subject(request.values.get("subject_id", ""))
    day = request.values.get("date") or str(date.today())
    if request.method == "POST":
        for s in enrolled(sub):
            status = request.form.get(f"s_{s['student_id']}")
            if status in ("P", "A"):
                q("""INSERT INTO attendance (student_id,subject_id,attendance_date,status) VALUES (%s,%s,%s,%s)
                     ON DUPLICATE KEY UPDATE status=VALUES(status)""", (s["student_id"], sub, day, status), write=True)
        flash(f"Attendance saved for {day}.")
        return redirect(url_for("attendance", subject_id=sub, date=day))
    rows = q("""SELECT st.student_id, st.first_name, st.last_name, a.status,
                (SELECT SUM(x.status='P') FROM attendance x WHERE x.student_id=st.student_id AND x.subject_id=%s) AS present,
                (SELECT COUNT(*) FROM attendance x WHERE x.student_id=st.student_id AND x.subject_id=%s) AS days
                FROM enrollment e JOIN student st ON st.student_id=e.student_id
                LEFT JOIN attendance a ON a.student_id=st.student_id AND a.subject_id=e.subject_id AND a.attendance_date=%s
                WHERE e.subject_id=%s ORDER BY st.student_id""", (sub, sub, day, sub))
    for r in rows:
        r["pc"] = pct(r["present"] or 0, r["days"])
    return render_template("attendance.html", subjects=subs, current=sub, rows=rows, day=day)


# ----------------------------------------------------------- student: me
def student_data(sid):
    """Everything one student may see: profile, marks, attendance, subjects they can still join."""
    s = q("""SELECT st.*, c.course_name FROM student st JOIN course c ON c.course_id=st.course_id
             WHERE st.student_id=%s""", (sid,), one=True) or abort(404)
    marks_rows = q("""SELECT su.subject_name, m.internal_marks, m.external_marks, m.total_marks, m.grade
                      FROM enrollment e JOIN subject su ON su.subject_id=e.subject_id
                      LEFT JOIN marks m ON m.student_id=e.student_id AND m.subject_id=e.subject_id
                      WHERE e.student_id=%s ORDER BY su.subject_id""", (sid,))
    att_rows = q("""SELECT su.subject_name, SUM(a.status='P') AS present, COUNT(a.attendance_id) AS days
                    FROM enrollment e JOIN subject su ON su.subject_id=e.subject_id
                    LEFT JOIN attendance a ON a.student_id=e.student_id AND a.subject_id=e.subject_id
                    WHERE e.student_id=%s GROUP BY su.subject_id, su.subject_name ORDER BY su.subject_id""", (sid,))
    for r in att_rows:
        r["present"] = int(r["present"] or 0)
        r["pc"] = pct(r["present"], r["days"])
    totals = [float(m["total_marks"]) for m in marks_rows if m["total_marks"] is not None]
    avg = round(sum(totals) / len(totals)) if totals else None
    open_subjects = q("""SELECT subject_id, subject_name FROM subject WHERE course_id=%s AND semester=%s
                         AND subject_id NOT IN (SELECT subject_id FROM enrollment WHERE student_id=%s)
                         ORDER BY subject_id""", (s["course_id"], s["semester"], sid))
    return dict(s=s, marks=marks_rows, att=att_rows, avg=avg,
                grade=grade_for(avg) if avg is not None else None, open_subjects=open_subjects)


@app.route("/me")
@login_required("student")
def me():
    return render_template("me.html", **student_data(session["sid"]))

@app.route("/me/enroll", methods=["POST"])
@login_required("student")
def me_enroll():
    sid, sub = session["sid"], request.form.get("subject_id", "")
    s = q("SELECT course_id, semester FROM student WHERE student_id=%s", (sid,), one=True)
    ok = q("SELECT semester FROM subject WHERE subject_id=%s AND course_id=%s AND semester=%s",
           (sub, s["course_id"], s["semester"]), one=True) if s else None
    if not ok:
        flash("You can only enroll in subjects offered for your course and semester.")
    elif q("SELECT 1 AS x FROM enrollment WHERE student_id=%s AND subject_id=%s", (sid, sub), one=True):
        flash("You are already enrolled in that subject.")
    else:
        q("INSERT INTO enrollment (student_id,subject_id,semester,enrollment_date) VALUES (%s,%s,%s,%s)",
          (sid, sub, ok["semester"], date.today()), write=True)
        flash("Enrolled. The subject now appears in your marks and attendance.")
    return redirect(url_for("me"))


# ------------------------------------------------------ student: Panini (assistant)
GRADE_SCALE = ("A+ is 90 and above, A is 80 to 89, B+ is 70 to 79, B is 60 to 69, C is 50 to 59, "
               "D is 40 to 49, and below 40 is F (fail). Your total for a subject is internal marks "
               "(out of 40) plus external marks (out of 60).")
SUGGEST = ["My attendance", "My marks", "Which subjects can I join?", "How are grades given?"]


def _n(x):
    return f"{float(x):g}"


def rule_reply(msg, d):
    """Answer from the student's own records. Returns (reply, suggestions)."""
    m = msg.lower()
    name = d["s"]["first_name"]
    names = [x["subject_name"] for x in d["marks"]]
    want = [n for n in names if any(w in m for w in re.findall(r"[a-z]{4,}", n.lower()))]

    def has(pattern):
        return re.search(pattern, m) is not None

    if has(r"\b(thanks|thank you|thx)\b"):
        return "You are welcome! Ask me anything else about your marks or attendance.", SUGGEST
    if has(r"\b(bye|goodbye)\b"):
        return "Goodbye, and good luck with your studies!", []
    if has(r"^\s*(hi|hello|hey|good (morning|afternoon|evening))\b"):
        return f"Hello {name}! I’m Panini, your campus assistant. I can help with your marks, attendance, grades and joining subjects. What would you like to know?", SUGGEST
    if has(r"how .*(grade|graded|calculated)|grad(e|ing) (scale|system|policy)|\bgrading\b|pass(ing)? mark|\bfail\b|\bpass\b"):
        return GRADE_SCALE, ["My marks", "My attendance"]
    if has(r"attend|absent|\bpresent\b|\b75\b|bunk|shortage"):
        rows = [a for a in d["att"] if not want or a["subject_name"] in want]
        if not rows:
            return "You are not enrolled in any subjects yet, so there is no attendance to show.", ["Which subjects can I join?"]
        lines = []
        for a in rows:
            if not a["days"]:
                lines.append(f"{a['subject_name']}: no attendance recorded yet.")
            elif a["present"] * 4 < a["days"] * 3:
                need = math.ceil(3 * a["days"] - 4 * a["present"])
                lines.append(f"{a['subject_name']}: {a['present']} of {a['days']} classes ({a['pc']}%), below the 75% minimum. "
                             f"Attend the next {need} classes in a row to reach 75%.")
            else:
                lines.append(f"{a['subject_name']}: {a['present']} of {a['days']} classes ({a['pc']}%), above the 75% minimum.")
        return "\n".join(lines), ["My marks", "How are grades given?"]
    if has(r"average|overall|cgpa|gpa"):
        if d["avg"] is None:
            return "No marks have been entered for you yet, so there is no average.", ["My attendance"]
        return f"Your average is {d['avg']} out of 100, which is grade {d['grade']}.", ["My marks", "How are grades given?"]
    if has(r"\bmarks?\b|\bscores?\b|\bresults?\b|grade|\btotal\b|internal|external|perform|how am i|how did i"):
        rows = [x for x in d["marks"] if not want or x["subject_name"] in want]
        if not rows:
            return "You are not enrolled in any subjects yet, so there are no marks to show.", ["Which subjects can I join?"]
        lines = []
        for x in rows:
            if x["total_marks"] is None:
                lines.append(f"{x['subject_name']}: marks not entered yet.")
            else:
                lines.append(f"{x['subject_name']}: internal {_n(x['internal_marks'])}, external {_n(x['external_marks'])}, "
                             f"total {_n(x['total_marks'])}, grade {x['grade']}.")
        return "\n".join(lines), ["My attendance", "How are grades given?"]
    if has(r"enrol|\bregister|\bjoin|\bsubjects?\b|\bcourses?\b|\badd\b"):
        have = ", ".join(names) if names else "none yet"
        if d["open_subjects"]:
            more = ", ".join(u["subject_name"] for u in d["open_subjects"])
            return (f"You are enrolled in: {have}.\nYou can still join: {more}.\n"
                    "Open My records and use the Enroll in a subject box near the bottom of the page."), ["My marks"]
        return (f"You are enrolled in: {have}.\nThere are no other subjects open for your semester. "
                "For anything else, ask the administrator."), ["My marks", "My attendance"]
    if has(r"password|log ?in|forgot|locked"):
        return "For password help, ask the administrator. They can set a new password for your Student ID.", []
    if has(r"contact|email|phone|office|address|admin|teacher|faculty|coordinator"):
        return "Email: info@nalandacampus.example\nPhone: 020-0000-0000 (Mon to Sat, 9:00 to 17:00)", []
    if has(r"\bhelp\b|what can you|\bmenu\b|\boptions?\b"):
        return "I can show your marks and grades, your attendance (and how many classes you need to reach 75%), explain how grades work, and tell you which subjects you can join.", SUGGEST
    return None


def claude_reply(msg, d):
    """Optional: use Claude when ANTHROPIC_API_KEY is set. Returns text, or None to fall back."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    s = d["s"]
    facts = [f"Student: {s['first_name']} {s['last_name']}, {s['course_name']}, semester {s['semester']}.",
             "Grade scale: " + GRADE_SCALE]
    for x in d["marks"]:
        facts.append(f"Marks, {x['subject_name']}: " + ("not entered yet" if x["total_marks"] is None else
                     f"internal {_n(x['internal_marks'])}/40, external {_n(x['external_marks'])}/60, "
                     f"total {_n(x['total_marks'])}, grade {x['grade']}"))
    for a in d["att"]:
        facts.append(f"Attendance, {a['subject_name']}: {a['present']} of {a['days']} classes. Minimum required is 75%.")
    facts.append("Subjects still open to join: " + (", ".join(u["subject_name"] for u in d["open_subjects"]) or "none"))
    system = ("You are Panini, the friendly assistant for Nalanda Campus. Help this one student with their marks, "
              "attendance, grades, joining subjects and study tips. Use only the facts below; never invent marks, "
              "dates or policies. If something is not in the facts, say so and suggest asking the administrator. "
              "Keep replies short, friendly and in plain text.\n\n" + "\n".join(facts))
    body = json.dumps({"model": os.environ.get("ASSISTANT_MODEL", "claude-sonnet-5-5"), "max_tokens": 400,
                       "system": system, "messages": [{"role": "user", "content": msg}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            out = json.load(resp)
        text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text").strip()
        return text or None
    except Exception:  # any failure (no internet, bad key, rate limit): use the built-in answers
        return None


# ---------------------------------------------- Panini for visitors, faculty and admin
START = {
    None: dict(greeting="Hi, I’m Panini, the Nalanda Campus assistant. Ask me about our programmes, admissions, exams, "
                        "scholarships, careers, internships or bootcamps.",
               chips=["Admissions", "Courses offered", "Scholarships", "Exam rules"],
               note="Panini answers from the college’s pages. For anything official, contact the college office."),
    "student": dict(greeting="Hi, I’m Panini, your campus assistant. I can help with your marks, attendance, grades and "
                             "joining subjects. What would you like to know?",
                    chips=SUGGEST, note="Answers come from your own records. Ask the administrator for official results."),
    "faculty": dict(greeting="Hi, I’m Panini. I can walk you through entering marks and marking attendance, or answer "
                             "questions about exams and grades.",
                    chips=["How do I enter marks?", "How do I mark attendance?", "How are grades given?"],
                    note="Panini answers from the college’s pages. For anything official, contact the administrator."),
    "admin": dict(greeting="Hi, I’m Panini. I can show you where things are in the admin portal, and tell you how many "
                           "sign-ups and messages are waiting.",
                  chips=["How many sign-ups are waiting?", "How do I add a student?", "How do I download a backup?"],
                  note="Panini answers from the college’s pages and live counts. Check the pages themselves for details."),
}


@app.context_processor
def panini_context():
    return dict(panini=START.get(session.get("role"), START[None]))


RATE = {}   # who asked recently: protects the public assistant from floods


def rate_limited(key, limit=30, window=60):
    now = time.time()
    if len(RATE) > 2000:
        RATE.clear()
    hits = [x for x in RATE.get(key, []) if now - x < window]
    limited = len(hits) >= limit
    if not limited:
        hits.append(now)
    RATE[key] = hits
    return limited


def _section(slug, kind, heading=None):
    for s in PAGES[slug]["sections"]:
        if s["type"] == kind and (heading is None or s.get("heading") == heading):
            return s
    return {}


COURSE_WORDS = [("C05", r"information technology|b\.?\s?sc\.?\s?\(?it\b|\bbsc ?it\b"), ("C01", r"computer science|b\.?\s?sc\.?\s?\(?cs\b|\bbsc ?cs\b"),
                ("C02", r"\bbba\b|business administration"), ("C03", r"\bbca\b|computer applications"), ("C04", r"b\.?\s?com|commerce")]


def courses_reply(m):
    """Programmes and their subjects, read live from the database."""
    try:
        courses = q("SELECT * FROM course ORDER BY course_id")
        hit = next((cid for cid, pat in COURSE_WORDS if re.search(pat, m)), None)
        sem = re.search(r"sem(?:ester)?\s*(\d+)|(\d+)(?:st|nd|rd|th)?\s*sem", m)
        course = next((c for c in courses if c["course_id"] == hit), None)
        if course and sem:
            n = int(sem.group(1) or sem.group(2))
            rows = q("SELECT subject_name FROM subject WHERE course_id=%s AND semester=%s ORDER BY subject_id", (hit, n))
            if rows:
                return f"{course['course_name']}, semester {n}: " + ", ".join(r["subject_name"] for r in rows) + "."
            return f"I could not find subjects for semester {n} of {course['course_name']}."
        if course:
            return (f"{course['course_name']} ({course['department']}): {course['duration_years']} years, "
                    f"{course['total_semesters']} semesters. Ask me for a semester, for example “{course['course_name'].split(' (')[0]} semester 2 subjects”.")
        if courses:
            return ("We offer " + str(len(courses)) + " programmes:\n" + "\n".join(
                f"• {c['course_name']}, {c['duration_years']} years" for c in courses) +
                    "\nAsk me about one of them, for example “BBA semester 3 subjects”.")
    except mysql.connector.Error:
        return "I could not read the course list right now. Please try again in a minute."
    return "No programmes are listed yet."


def general_reply(msg, role=None):
    """Answers about the college itself, from content.py and the database. Returns (reply, suggestions) or None."""
    m = msg.lower()
    chips = START.get(role, START[None])["chips"]

    def has(p):
        return re.search(p, m) is not None

    if has(r"\b(thanks|thank you|thx)\b"):
        return "You are welcome! Ask me anything else.", chips
    if has(r"\b(bye|goodbye)\b"):
        return "Goodbye! Come back any time.", []
    if has(r"^\s*(hi|hello|hey|good (morning|afternoon|evening))\b"):
        return START.get(role, START[None])["greeting"], chips
    if has(r"who are you|what are you|your name|what is panini|are you (a )?(real|human|bot|person)"):
        return ("I am Panini, the assistant for Nalanda Campus. I am a computer program, not a person. I answer from the "
                "college’s own pages, and for signed-in students from their own records."), chips
    if has(r"scholar|fee support|concession|financial aid"):
        cards = _section("scholarships", "cards", "Scholarships and fee support").get("cards", [])
        return ("Scholarships and fee support:\n" + "\n".join(f"• {c['title']}: {c['text']}" for c in cards) +
                "\nSee the Scholarship info page, or use Contact us to ask."), chips
    if has(r"\bfees?\b|tuition|how much (does|is)|\bcost"):
        return "I do not have fee details. Please ask the college office through the Contact us page.", chips
    if has(r"career|\bjobs?\b|vacanc|hiring|open position"):
        cards = _section("careers", "cards").get("cards", [])
        return ("Open positions:\n" + "\n".join(f"• {c['title']} ({c['meta'][0]}, {c['meta'][1]})" for c in cards) +
                "\nSee the Careers page and use Apply to write to us."), chips
    if has(r"internship|\bintern\b"):
        cards = _section("internships", "cards").get("cards", [])
        return ("Internships:\n" + "\n".join(f"• {c['title']} ({c['meta'][0]}, {c['meta'][1]})" for c in cards) +
                "\nSee the Internships page and use Apply."), chips
    if has(r"bootcamp|workshop|short course"):
        cards = _section("bootcamps", "cards").get("cards", [])
        return ("Bootcamps:\n" + "\n".join(f"• {c['title']}: {c['meta'][0]}, {c['meta'][2].lower()}" for c in cards) +
                "\nUse Register interest on the Bootcamps page."), chips
    if has(r"eligib|who can apply|qualification"):
        rows = _section("admissions", "table", "Eligibility").get("rows", [])
        return "Eligibility:\n" + "\n".join(f"• {r[0]}: {r[1]}" for r in rows), ["How do I apply?", "Courses offered"]
    if has(r"admission|apply|how to join|documents"):
        steps = _section("admissions", "steps").get("steps", [])
        return ("How to apply:\n" + "\n".join(f"{i}. {s['title']}: {s['text']}" for i, s in enumerate(steps, 1))), ["Eligibility", "Scholarships"]
    if has(r"\bexams?\b|time ?table|hall ticket|pass mark|re-?check|\bpassing\b"):
        basics = _section("exams", "cards", "The basics").get("cards", [])
        sched = next((s for s in PAGES["exams"]["sections"] if s["type"] == "table" and s.get("heading", "").startswith("Semester IV")), {})
        rows = sched.get("rows", [])
        line = f"\nSemester IV exams run from {rows[0][0]} to {rows[-1][0]} (sample timetable, see the Exam info page)." if rows else ""
        return "Exam rules:\n" + "\n".join(f"• {c['title']}: {c['text']}" for c in basics) + line, ["How are grades given?", "Scholarships"]
    if has(r"grad(e|ing)|marking scheme|marks scheme"):
        return GRADE_SCALE, chips
    if has(r"notice|announcement|\bnews\b|\bevents?\b"):
        rows = _section("notices", "table").get("rows", [])[:3]
        return "Latest notices:\n" + "\n".join(f"• {r[0]}: {r[1]}" for r in rows), chips
    if has(r"\bcourses?\b|programme|\bprograms?\b|degree|\bbba\b|\bbca\b|b\.?\s?com|commerce|b\.?\s?sc|computer science|information technology|\bsubjects?\b|semester|syllabus"):
        return courses_reply(m), ["Admissions", "Eligibility", "Scholarships"]
    if has(r"sign ?up|register|create (an )?account|new account"):
        return ("To sign up, click Sign up in the menu, choose Student or Faculty, fill in the form and send it. The administrator "
                "approves it, and then you can sign in with your Student ID or Faculty ID, or with your email."), chips
    if has(r"log ?in|sign ?in|password|forgot|locked out"):
        return ("Sign in from Portal login with your Student ID, faculty ID, username, or the email you signed up with. "
                "If you forgot your password, ask the administrator to help you reset it. If you signed up recently, "
                "wait for the administrator’s approval first."), chips
    if has(r"contact|e-?mail|phone|\bcall\b|address|office|timing|hours|where (are|is)|location"):
        return "Email: info@nalandacampus.example\nPhone: 020-0000-0000 (Mon to Sat, 9:00 to 17:00)\nAddress: Nalanda Campus, Pune, Maharashtra", chips
    if has(r"\bhelp\b|what can you|\bmenu\b|\boptions?\b"):
        if role == "student":
            return "I can show your marks and grades, your attendance, how grades work and which subjects you can join, and also answer questions about the college.", chips
        return ("I can tell you about our programmes and subjects, admissions and eligibility, exams and grades, scholarships, "
                "careers, internships, bootcamps, notices and how to contact us."), chips
    return None


def staff_reply(msg, role):
    """Help with the portal for admin and faculty. Returns (reply, suggestions) or None."""
    m = msg.lower()
    admin = role == "admin"
    chips = START[role]["chips"]

    def has(p):
        return re.search(p, m) is not None

    def count(sql):
        return q(sql, one=True)["n"]

    if has(r"enter.*marks|add.*marks|marks entry|\bhow\b.*marks|upload marks"):
        return ("Open Marks, choose the subject, type each student’s internal marks (0 to 40) and external marks (0 to 60), then "
                "click Save marks. The total and grade are worked out for you."), chips
    if has(r"attendance"):
        return ("Open Attendance, choose the subject and the date, mark each student P (present) or A (absent), then click Save "
                "attendance. Saving again for the same date updates it."), chips
    if has(r"\bpass\b|grad(e|ing)|scale"):
        return GRADE_SCALE, chips
    if not admin:
        if has(r"add student|approv|catalog|backup|report|message|enrol"):
            return "That is done by the administrator. Please contact them or use the Contact us page.", chips
        return None
    if has(r"pending|waiting|approv|sign ?-?up"):
        n = count("SELECT COUNT(*) AS n FROM registration_request")
        return (f"{n} sign-up request(s) are waiting. Open Approvals and click Approve or Reject. Approving gives the person a "
                "Student ID or Faculty ID."), chips
    if has(r"message|enquir|contact form"):
        n = count("SELECT COUNT(*) AS n FROM contact_message")
        return f"There are {n} message(s) from the Contact us form. Open Messages to read or delete them.", chips
    if has(r"how many.*student|number of students|student count"):
        return f"There are {count('SELECT COUNT(*) AS n FROM student')} students in the system.", chips
    if has(r"add.*student|new student|register student"):
        return ("Open Students, fill in the form and click Add student. Leave the password blank to get a generated one. "
                "The Student ID and password are shown once, so note them down."), chips
    if has(r"reset.*password|change.*password|forgot|password"):
        return ("For a student: open Students, click Edit, and type a New password. Faculty and admin passwords cannot be "
                "changed from the site yet; the README shows a short command to reset one."), chips
    if has(r"catalog|add.*(course|subject)|new (course|subject)"):
        return "Open Catalog to add or remove courses and subjects. Removing a subject also removes its enrollments, marks and attendance.", chips
    if has(r"enrol"):
        return "Open Enrollment, pick the student and the subject, and click Enroll student.", chips
    if has(r"backup|download|export|csv|report"):
        return "Open Reports. Download as CSV gives the class summary, and Download full backup (ZIP) gives every table as a CSV file. Passwords are never included.", chips
    return None


@app.route("/assistant", methods=["POST"])
def assistant():
    """Panini: answers for visitors, students, faculty and admin."""
    role = session.get("role")
    if rate_limited(("assistant", session.get("uid") or request.remote_addr)):
        return jsonify(reply="You are asking very quickly. Please wait a minute and try again.", suggestions=[], source="campus"), 429
    chips = START.get(role, START[None])["chips"]
    msg = ((request.get_json(silent=True) or {}).get("message") or "").strip()[:500]
    if not msg:
        return jsonify(reply="Type a question and I will try to help.", suggestions=chips, source="campus")
    if role == "student":
        d = student_data(session["sid"])
        text = claude_reply(msg, d)   # Claude mode is for signed-in students only
        if text:
            return jsonify(reply=text, suggestions=chips, source="claude")
        out = rule_reply(msg, d) or general_reply(msg, role)
        none_text = ("I am not sure about that one. I can help with your marks, attendance, grades and joining subjects. "
                     "For anything else, please ask the administrator.")
    elif role in ("admin", "faculty"):
        out = staff_reply(msg, role) or general_reply(msg, role)
        none_text = ("I am not sure about that one. I can help with entering marks, attendance and grades"
                     + (", approvals, messages and the catalog" if role == "admin" else "") + ", or answer questions about the college.")
    else:
        out = general_reply(msg, role)
        none_text = ("I am not sure about that one. I can tell you about our programmes, admissions, exams, scholarships, "
                     "careers, internships and bootcamps. For anything else, please use the Contact us page.")
    reply, suggestions = out if out else (none_text, chips)
    return jsonify(reply=reply, suggestions=suggestions, source="campus")


# ------------------------------------------------------------- public pages
def programmes():
    """The programmes for the home page (empty if the database is unreachable)."""
    try:
        return q("SELECT * FROM course ORDER BY course_id")
    except mysql.connector.Error:
        return []


def catalog_sections():
    """Programmes and subjects straight from the database (empty if the database is unreachable)."""
    try:
        courses = q("SELECT * FROM course ORDER BY course_id")
        subjects = q("SELECT subject_id, subject_name, course_id, semester, credits, subject_type "
                     "FROM subject ORDER BY semester, subject_id")
    except mysql.connector.Error:
        return []
    out = [dict(type="table", heading="Programmes offered", head=["Programme", "Department", "Duration", "Semesters"],
                rows=[[c["course_name"], c["department"], f"{c['duration_years']} years", c["total_semesters"]] for c in courses])]
    for c in courses:
        mine = [u for u in subjects if u["course_id"] == c["course_id"]]
        rows = [[f"Semester {s}", ", ".join(u["subject_name"] for u in mine if u["semester"] == s)]
                for s in sorted({u["semester"] for u in mine})]
        if rows:
            out.append(dict(type="table", heading=f"{c['course_name']}: subjects by semester", head=["Semester", "Subjects"], rows=rows))
    return out


def make_page(slug):
    def view():
        page = dict(PAGES[slug])
        if slug == "courses":
            page["sections"] = catalog_sections() + page["sections"]
        return render_template("page.html", page=page)
    view.__name__ = "page_" + slug
    return view


PAGES["courses"] = dict(
    title="Courses", intro="What you can study at Nalanda Campus, read live from the college database.",
    sections=[dict(type="text", heading="Learning by doing", paras=[
        "Every subject combines lectures with lab work. Subjects, credits and semesters below are the same ones used by the "
        "student portal for enrollment, marks and attendance."])])
for _slug in PAGES:
    app.add_url_rule("/" + _slug, "page_" + _slug, make_page(_slug))


@app.route("/contact", methods=["GET", "POST"])
def contact():
    f = dict(name="", email="", subject=request.args.get("subject", "")[:100], message="")
    if request.method == "POST":
        if request.form.get("website"):  # hidden trap field: real people leave it empty
            return redirect(url_for("contact"))
        f = {k: request.form.get(k, "").strip() for k in ("name", "email", "subject", "message")}
        problem = None
        if not f["name"] or len(f["name"]) > 60:
            problem = "Enter your name (up to 60 characters)."
        elif not re.fullmatch(r"\S+@\S+\.\S+", f["email"]) or len(f["email"]) > 60:
            problem = "Enter a valid email address, like name@example.com."
        elif not f["subject"] or len(f["subject"]) > 100:
            problem = "Enter a subject (up to 100 characters)."
        elif not 10 <= len(f["message"]) <= 1000:
            problem = "Your message should be between 10 and 1000 characters."
        if problem:
            flash(problem)
        else:
            q("INSERT INTO contact_message (name,email,subject,message,created_at) VALUES (%s,%s,%s,%s,%s)",
              (f["name"], f["email"], f["subject"], f["message"], datetime.now()), write=True)
            flash("Thank you. Your message has reached the college office.")
            return redirect(url_for("contact"))
    return render_template("contact.html", f=f)


# --------------------------------------------------- admin: messages, catalog
@app.route("/messages")
@login_required("admin")
def messages():
    return render_template("messages.html", rows=q("SELECT * FROM contact_message ORDER BY created_at DESC, message_id DESC"))


@app.route("/messages/<int:mid>/delete", methods=["POST"])
@login_required("admin")
def delete_message(mid):
    q("DELETE FROM contact_message WHERE message_id=%s", (mid,), write=True)
    flash("Message deleted.")
    return redirect(url_for("messages"))


@app.route("/catalog")
@login_required("admin")
def catalog():
    return render_template(
        "catalog.html",
        courses=q("SELECT * FROM course ORDER BY course_id"),
        subjects=q("""SELECT su.*, c.course_name FROM subject su JOIN course c ON c.course_id=su.course_id
                      ORDER BY su.course_id, su.semester, su.subject_id"""))


def _int(name, lo, hi):
    try:
        v = int(request.form.get(name, ""))
    except ValueError:
        return None
    return v if lo <= v <= hi else None


@app.route("/catalog/course/add", methods=["POST"])
@login_required("admin")
def add_course():
    cid, name, dept = (request.form.get(k, "").strip() for k in ("course_id", "course_name", "department"))
    cid = cid.upper()
    years, sems = _int("duration_years", 1, 6), _int("total_semesters", 1, 12)
    if not re.fullmatch(r"[A-Z0-9]{2,10}", cid):
        flash("Course ID must be 2 to 10 letters or digits.")
    elif not name or len(name) > 50 or not dept or len(dept) > 40:
        flash("Enter a course name (up to 50 characters) and a department (up to 40).")
    elif years is None or sems is None:
        flash("Duration must be 1 to 6 years and semesters 1 to 12.")
    else:
        try:
            q("INSERT INTO course VALUES (%s,%s,%s,%s,%s)", (cid, name, dept, years, sems), write=True)
            flash(f"Course {name} added.")
        except mysql.connector.IntegrityError:
            flash(f"Course ID {cid} already exists.")
    return redirect(url_for("catalog"))


@app.route("/catalog/subject/add", methods=["POST"])
@login_required("admin")
def add_subject():
    sid, name = (request.form.get(k, "").strip() for k in ("subject_id", "subject_name"))
    sid, cid, kind = sid.upper(), request.form.get("course_id", ""), request.form.get("subject_type", "")
    sem, credits = _int("semester", 1, 12), _int("credits", 1, 10)
    course = q("SELECT total_semesters FROM course WHERE course_id=%s", (cid,), one=True)
    if not re.fullmatch(r"[A-Z0-9]{3,10}", sid):
        flash("Subject ID must be 3 to 10 letters or digits.")
    elif not name or len(name) > 50:
        flash("Enter a subject name (up to 50 characters).")
    elif not course:
        flash("Choose a course.")
    elif sem is None or sem > course["total_semesters"]:
        flash(f"Semester must be between 1 and {course['total_semesters']} for that course.")
    elif credits is None or kind not in ("Theory", "Practical"):
        flash("Credits must be 1 to 10, and the type Theory or Practical.")
    else:
        try:
            q("INSERT INTO subject VALUES (%s,%s,%s,%s,%s,%s)", (sid, name, cid, sem, credits, kind), write=True)
            flash(f"Subject {name} added.")
        except mysql.connector.IntegrityError:
            flash(f"Subject ID {sid} already exists.")
    return redirect(url_for("catalog"))


@app.route("/catalog/subject/<sid>/delete", methods=["POST"])
@login_required("admin")
def delete_subject(sid):
    q("DELETE FROM subject WHERE subject_id=%s", (sid,), write=True)
    flash("Subject removed along with its enrollments, marks and attendance.")
    return redirect(url_for("catalog"))


@app.route("/catalog/course/<cid>/delete", methods=["POST"])
@login_required("admin")
def delete_course(cid):
    try:
        q("DELETE FROM course WHERE course_id=%s", (cid,), write=True)
        flash("Course removed.")
    except mysql.connector.IntegrityError:
        flash("That course still has students or subjects. Remove them first.")
    return redirect(url_for("catalog"))


# ------------------------------------------------------------------- backup
BACKUP = {
    "course": ["course_id", "course_name", "department", "duration_years", "total_semesters"],
    "student": ["student_id", "first_name", "last_name", "email", "phone", "date_of_birth", "gender", "address",
                "city", "admission_date", "course_id", "semester"],
    "subject": ["subject_id", "subject_name", "course_id", "semester", "credits", "subject_type"],
    "enrollment": ["enrollment_id", "student_id", "subject_id", "semester", "enrollment_date"],
    "marks": ["mark_id", "student_id", "subject_id", "internal_marks", "external_marks", "total_marks", "grade"],
    "attendance": ["attendance_id", "student_id", "subject_id", "attendance_date", "status", "remarks"],
    "administrator": ["admin_id", "admin_name", "email"],
    "faculty": ["faculty_id", "first_name", "last_name", "email", "phone", "department"],
    "user_login": ["user_id", "username", "role", "student_id", "admin_id", "faculty_id", "last_login"],  # no password hashes
    "registration_request": ["request_id", "role", "first_name", "last_name", "email", "phone", "date_of_birth", "gender",
                             "address", "city", "course_id", "semester", "department", "created_at"],  # no password hashes
    "contact_message": ["message_id", "name", "email", "subject", "message", "created_at"],
}


@app.route("/backup")
@login_required("admin")
def backup():
    """Download every table as a CSV file inside one ZIP. Passwords are never included."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for table, cols in BACKUP.items():
            out = io.StringIO()
            w = csv.writer(out)
            w.writerow(cols)
            for r in q(f"SELECT {', '.join(cols)} FROM {table}"):
                w.writerow(["" if r[c] is None else r[c] for c in cols])
            z.writestr(table + ".csv", out.getvalue())
    return Response(buf.getvalue(), mimetype="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=backup_{date.today()}.zip"})


# ------------------------------------------------- sign-up and admin approval
def next_id(prefix, table, col, start=1001):
    """Next free ID such as S1027 or F1002 (table and column names are fixed constants)."""
    used = [int(r[col][len(prefix):]) for r in q(f"SELECT {col} FROM {table}") if re.fullmatch(prefix + r"\d+", str(r[col]))]
    return f"{prefix}{max(used + [start - 1]) + 1}"


SIGNUP_FIELDS = ["first_name", "last_name", "email", "phone", "date_of_birth", "gender", "address", "city",
                 "course_id", "semester", "department"]


def validate_signup(kind, f, pw, pw2):
    """Return an error message, or None when the sign-up form is valid."""
    if kind == "student":
        problem = validate_student(dict(f, student_id="x"), editing=True)
        if problem:
            return problem
        course = q("SELECT total_semesters FROM course WHERE course_id=%s", (f["course_id"],), one=True)
        if not course:
            return "Choose a course."
        if not f["semester"].isdigit() or not 1 <= int(f["semester"]) <= course["total_semesters"]:
            return f"Semester must be between 1 and {course['total_semesters']}."
    else:
        if not f["first_name"] or not f["last_name"] or len(f["first_name"]) > 30 or len(f["last_name"]) > 30:
            return "Enter both first and last name (up to 30 characters each)."
        if not re.fullmatch(r"\S+@\S+\.\S+", f["email"]) or len(f["email"]) > 60:
            return "Enter a valid email address, like name@example.com."
        if not re.fullmatch(r"\d{10}", f["phone"]):
            return "Phone number must be exactly 10 digits."
        if not f["department"] or len(f["department"]) > 40:
            return "Enter your department (up to 40 characters)."
    if len(pw) < 8 or len(pw) > 100:
        return "Choose a password of at least 8 characters."
    if pw != pw2:
        return "The two passwords do not match."
    for table in ("student", "faculty", "registration_request"):  # fixed names, not user input
        if q(f"SELECT 1 AS x FROM {table} WHERE email=%s", (f["email"],), one=True):
            return "That email is already registered or waiting for approval."
    if q("SELECT COUNT(*) AS n FROM registration_request", one=True)["n"] >= 200:
        return "Too many sign-up requests are waiting right now. Please try again later."
    return None


@app.route("/signup")
def signup():
    return render_template("signup.html", kind=None, f={}, courses=[])


@app.route("/signup/<kind>", methods=["GET", "POST"])
def signup_form(kind):
    if kind not in ("student", "faculty"):
        abort(404)
    courses = q("SELECT course_id, course_name FROM course ORDER BY course_id") if kind == "student" else []
    f = {k: "" for k in SIGNUP_FIELDS}
    f["semester"] = "4"
    if request.method == "POST":
        if request.form.get("website"):  # hidden trap field: real people leave it empty
            return redirect(url_for("signup"))
        f = {k: request.form.get(k, "").strip() for k in SIGNUP_FIELDS}
        pw, pw2 = request.form.get("password", ""), request.form.get("password2", "")
        problem = validate_signup(kind, f, pw, pw2)
        if problem:
            flash(problem)
        else:
            student = kind == "student"
            q("""INSERT INTO registration_request (role,first_name,last_name,email,phone,date_of_birth,gender,address,
                 city,course_id,semester,department,password_hash,created_at)
                 VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
              (kind, f["first_name"], f["last_name"], f["email"], f["phone"],
               f["date_of_birth"] if student else None, f["gender"] if student else None,
               f["address"] if student else None, f["city"] if student else None,
               f["course_id"] if student else None, int(f["semester"]) if student else None,
               None if student else f["department"], generate_password_hash(pw), datetime.now()), write=True)
            flash("Your sign-up request has been sent. After the administrator approves it, sign in with your email and password.")
            return redirect(url_for("login"))
    return render_template("signup.html", kind=kind, f=f, courses=courses)


@app.route("/approvals")
@login_required("admin")
def approvals():
    return render_template("approvals.html", rows=q("SELECT * FROM registration_request ORDER BY created_at, request_id"))


@app.route("/approvals/<int:rid>/approve", methods=["POST"])
@login_required("admin")
def approve(rid):
    r = q("SELECT * FROM registration_request WHERE request_id=%s", (rid,), one=True)
    if not r:
        flash("That request is no longer there.")
        return redirect(url_for("approvals"))
    try:
        if r["role"] == "student":
            if not q("SELECT total_semesters FROM course WHERE course_id=%s", (r["course_id"],), one=True):
                flash("That course no longer exists. Reject this request, or add the course in Catalog first.")
                return redirect(url_for("approvals"))
            ident = next_id("S", "student", "student_id")
            insert_student(dict(student_id=ident, first_name=r["first_name"], last_name=r["last_name"], email=r["email"],
                                phone=r["phone"], date_of_birth=r["date_of_birth"], gender=r["gender"], address=r["address"],
                                city=r["city"], course_id=r["course_id"], semester=r["semester"]),
                           None, password_hash=r["password_hash"])
            label = "Student ID " + ident
        else:
            ident = next_id("F", "faculty", "faculty_id")
            q("INSERT INTO faculty VALUES (%s,%s,%s,%s,%s,%s)",
              (ident, r["first_name"], r["last_name"], r["email"], r["phone"], r["department"]), write=True)
            q("INSERT INTO user_login (username,password_hash,role,faculty_id) VALUES (%s,%s,'faculty',%s)",
              (ident, r["password_hash"], ident), write=True)
            label = "Faculty ID " + ident
    except mysql.connector.IntegrityError:
        flash("Could not approve: that email or ID is already in use. Check the lists, or reject this request.")
        return redirect(url_for("approvals"))
    q("DELETE FROM registration_request WHERE request_id=%s", (rid,), write=True)
    flash(f"Approved {r['first_name']} {r['last_name']}. {label}. They can sign in with that ID or with their email.")
    return redirect(url_for("approvals"))


@app.route("/approvals/<int:rid>/reject", methods=["POST"])
@login_required("admin")
def reject(rid):
    q("DELETE FROM registration_request WHERE request_id=%s", (rid,), write=True)
    flash("Request rejected and deleted.")
    return redirect(url_for("approvals"))


# ------------------------------------------------------------- error screens
def error_page(code, title, text):
    return render_template("error.html", code=code, title=title, text=text), code


@app.errorhandler(403)
def forbidden(_):
    return error_page(403, "This page is not for your account", "Your account does not have access to this page. Use the menu to go back to your own pages.")


@app.errorhandler(404)
def not_found(_):
    return error_page(404, "We could not find that page", "The link may be old or mistyped. Try the menu, or go back to the home page.")


@app.errorhandler(mysql.connector.Error)
def database_down(_):
    return error_page(503, "The database is not available", "The college database could not be reached. Please try again in a minute, or tell the administrator.")


@app.errorhandler(500)
def server_error(_):
    return error_page(500, "Something went wrong on our side", "The problem has not changed your data. Please try again, or tell the administrator.")


if __name__ == "__main__":
    try:
        init_db()
    except mysql.connector.Error as err:
        raise SystemExit(f"\nCould not set up the MySQL database: {err}\n"
                         "Start MySQL and check DB_USER / DB_PASSWORD (see README.md).\n")
    app.run(debug=True)
