# Nalanda Campus: Cloud-Based Student Management System

Mini project for Cloud Computing (S.Y. B.Sc. Computer Science). Built with **HTML, CSS, JavaScript, Python Flask and MySQL**, following the design in the project report: the 8 tables from section 3, and the Administrator and Student roles from the use case diagram.

**Administrator** adds, edits and removes students and manages courses and subjects (Catalog), enrolls them in subjects, enters internal and external marks (grades are calculated), records attendance subject by subject, reads messages from the Contact us form, downloads a CSV report and a full backup (ZIP of CSV files, no passwords).
**Student** signs in with their Student ID and sees only their own marks, grades and attendance, and can enroll in subjects offered for their course and semester.

## Setup (Windows)

1. Install **Python 3.10+** (python.org) and **MySQL 8.0.16 or newer**. XAMPP is the easy way: start "MySQL" in the XAMPP Control Panel. Check that its MySQL/MariaDB version supports CHECK constraints (older versions accept them but do not enforce them; the app also validates marks itself).
2. Open a terminal in this folder and install the packages:

       pip install -r requirements.txt

3. Tell the app your MySQL login (XAMPP default is user `root`, empty password):

       set DB_USER=root
       set DB_PASSWORD=

4. Run the app:

       python app.py

   The database `student_mgmt`, all 8 tables and sample data are created automatically. You can also run `schema.sql` yourself in phpMyAdmin or the MySQL shell.
5. Open http://127.0.0.1:5000

## Logins

The login page has a **Remember me on this computer** box. Ticked, you stay signed in for 30 days; unticked, you are signed out when the browser closes. Your password is never stored by the app. To let Chrome save the password itself, accept its "Save password?" prompt after you sign in.

- Administrator: `admin` / `admin123` (change it before sharing the app)
- Sample student: `S1024` / `student123`
- Sample faculty: `F1001` / `faculty123`
- Anyone you approve can sign in with their ID **or the email they signed up with**.
- New students: the login (Student ID and password) is shown once after adding.

## Programmes

Five programmes are added automatically when the app starts, each with 5 subjects in each of its 6 semesters: B.Sc. Computer Science, BBA, BCA, B.Com. and B.Sc. Information Technology. Admins can add or remove courses and subjects in **Catalog**. To change the sample subjects, edit `seed_data.py`. Programmes missing from the database are added again on the next start.

## Website pages (no login needed)

Home, About us, Courses (read live from the database), Admissions, Exam info, Scholarship info, Careers, Internships, Bootcamps, Notices and Contact us. The Contact us form saves messages in the `contact_message` table for the administrator, and the "Apply" and "Register interest" buttons open it with the subject filled in. The text on these pages is sample content: edit `content.py` to change it.

Friendly error screens appear for pages that do not exist, pages a user may not open, and when the database is unavailable.

## Not included

- Uploading documents to cloud storage (the report mentions an upload form)
- An activity log of who changed what

## Sign up and approval

Students and faculty create their own account from **Sign up** (top menu, or "Create an account" on the login page). The request is saved in `registration_request` and **no account exists yet**. The administrator opens **Approvals** and clicks Approve or Reject. Approving a student creates their record, a Student ID such as S1027, and enrolls them in their semester's subjects. Approving faculty creates a Faculty ID such as F1002. Passwords are hashed from the moment they are typed, and sign-ups need a password of at least 8 characters.

**Faculty** see Overview, Marks and Attendance only. They cannot add students, change the catalog, read messages, download reports or approve sign-ups. Faculty can enter marks and attendance for any subject, because the project has no table that says which teacher teaches which subject.

If you ran an older version, `python app.py` upgrades your database by itself (adds the faculty login column and the sign-up table). Your data is kept.

## Panini, the campus assistant

Panini is a chatbot: the round avatar with a green dot in the bottom-right corner of every page, for everyone. Click it to open the chat window (a small "Hi, I'm Panini" bubble also appears once per visit). It needs no internet and no key.

- **Visitors:** programmes and subjects (read from the database, for example "BBA semester 2 subjects"), admissions and eligibility, exam rules, grades, scholarships, careers, internships, bootcamps, notices and contact details. The answers come from the pages in `content.py`.
- **Students:** all of the above, plus their own marks and grades, attendance (and how many classes they need to reach 75%) and which subjects they can join. A student can never ask about another student.
- **Faculty:** how to enter marks and take attendance, the grade scale, and the college questions above.
- **Admin:** where things are in the portal (add a student, approvals, catalog, backup) and live counts of students, sign-ups waiting and messages.

Panini says so when it is not sure, and it is limited to 30 questions a minute per person.

**Optional Claude mode (students only):** if you set an API key before running, Panini uses Claude for signed-in students' questions, still using only that student's own facts:

    set ANTHROPIC_API_KEY=your-key-here
    python app.py

With a key set, that student's marks and attendance are sent to Anthropic to produce each answer, so only turn it on if your college allows it. Visitors, faculty and admin never use Claude. If the key is missing or the internet is down, Panini falls back to the built-in answers automatically. Set `ASSISTANT_MODEL` to change the model.

## Reset a password

Student passwords: sign in as admin, open **Students**, click **Edit** and type a New password. Faculty and admin passwords cannot be changed from the site yet. In a terminal opened in this folder, with `DB_USER` and `DB_PASSWORD` set as in the setup steps, run this (change `F1001` to the login name and `NewPass123` to the new password):

    python -c "from app import q; from werkzeug.security import generate_password_hash as g; q('UPDATE user_login SET password_hash=%s WHERE username=%s', (g('NewPass123'), 'F1001'), write=True)"

## Campus photo and logo

The home page shows a drawn campus scene (`static/campus.svg`). To use a real photo instead, save it as `static/campus.jpg` (or `.png`, `.webp`) and refresh; no code change is needed. To use your own logo, replace `static/logo.svg`.

## Project structure

    app.py            Flask routes, MySQL queries, login, roles and the assistant
    schema.sql        The 8 tables: course, student, subject, enrollment, marks,
                      attendance, administrator, user_login
    content.py        Sample text for the public pages (edit this)
    templates/        HTML pages (Jinja2)
    static/           style.css and main.js
    requirements.txt  Python packages

## Report mapping

| Report section | Where in the app |
|---|---|
| 2.2 End users | `user_login.role`: admin, faculty or student, with admin approval of new sign-ups |
| 2.3 Input data | Login, student registration, enrollment, marks entry, attendance and search forms |
| 2.4 Output information | Overview, student record, report screens, confirmation and error messages |
| 3.3 Tables | `schema.sql` |
| 3.4 Normalization | Enrollment, marks and attendance link students to subjects by key, nothing repeated |
| 4.5 Use cases | Login, Enroll in Subject, View Marks and Attendance, Manage Students, Manage Marks, Generate Reports, Backup Data |
| 2.3 Feedback form | Contact us form and the admin Messages page |
| 2.4 Error screen | Friendly 403, 404 and database-down pages |

Passwords are stored hashed and every query is parameterised. This is a college project, so before putting it on the internet, set a real `SECRET_KEY`, change the admin password, use HTTPS and add CSRF protection.
