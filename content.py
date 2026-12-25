"""Sample content for the public pages of Nalanda Campus.

Everything here is demonstration text for a college mini project. Edit it freely:
each page has a title, an intro and a list of sections. Section types:
  text   -> paras
  cards  -> cards   (each: title, text, meta list, optional enquire subject + cta label)
  table  -> head, rows, optional note
  steps  -> steps   (each: title, text)
"""

PAGES = {
    "about": dict(
        title="About us",
        intro="A college of science, commerce and management where records, results and learning all live in the cloud.",
        sections=[
            dict(type="text", heading="Who we are", paras=[
                "Nalanda Campus is a college of science, commerce and management built around a simple idea: students should be able to "
                "see their own progress without standing in a queue. Marks, attendance and enrollment are kept in one "
                "secure cloud-based system that students and staff can reach from anywhere.",
                "The campus takes its name from the ancient centre of learning at Nalanda, a place where people came "
                "to study, debate and build knowledge together."]),
            dict(type="cards", heading="What guides us", cards=[
                dict(title="Vision", text="To be a college where every student can learn, build and prove their skills with technology."),
                dict(title="Mission", text="Teach computer science with hands-on labs, honest assessment and open access to a student's own records."),
                dict(title="Values", text="Curiosity, integrity and care for one another. Every result is explained, every question gets an answer."),
            ]),
            dict(type="table", heading="At a glance", head=["Item", "Details"], rows=[
                ["Programmes", "BBA, BCA, B.Com., B.Sc. Computer Science and B.Sc. Information Technology"], ["Duration", "3 years, 6 semesters each"],
                ["Assessment", "40 internal + 60 external marks per subject"],
                ["Minimum attendance", "75% in every subject"], ["Student portal", "Marks, attendance and enrollment online"]]),
        ]),

    "admissions": dict(
        title="Admissions",
        intro="Admissions are open for the 2026–27 batch of BBA, BCA, B.Com. and B.Sc. programmes.",
        sections=[
            dict(type="steps", heading="How to apply", steps=[
                dict(title="Send an enquiry", text="Use the Contact us form to tell us your name, email and the programme you want."),
                dict(title="Submit documents", text="Bring your mark sheets, ID proof and passport-size photographs to the college office."),
                dict(title="Merit list", text="Applications are ranked on previous exam marks. The list is posted on the notice board."),
                dict(title="Confirm your seat", text="Pay the fees within the date given and collect your Student ID."),
                dict(title="Get your portal login", text="The administrator creates your account, and you can sign in to the student portal."),
            ]),
            dict(type="table", heading="Eligibility", head=["Programme", "Eligibility", "Duration"], rows=[
                ["B.Sc. Computer Science", "12th pass (any stream); Mathematics or Computer Science preferred", "3 years"],
                ["B.Sc. Information Technology", "12th pass (any stream); Mathematics preferred", "3 years"],
                ["BCA", "12th pass (any stream); Mathematics preferred", "3 years"],
                ["BBA", "12th pass in any stream", "3 years"],
                ["B.Com.", "12th pass; Commerce preferred", "3 years"]],
                 note="Sample criteria for this demonstration. Confirm details with the college office."),
            dict(type="cards", heading="Documents to bring", cards=[
                dict(title="Academic", text="12th mark sheet and passing certificate, leaving certificate."),
                dict(title="Identity", text="Aadhaar or another photo ID, and four passport-size photographs."),
                dict(title="Other", text="Category or income certificate if you are applying for a scholarship."),
            ]),
        ]),

    "exams": dict(
        title="Exam info",
        intro="How exams, marks and results work at Nalanda Campus. These are the same rules the student portal uses.",
        sections=[
            dict(type="cards", heading="The basics", cards=[
                dict(title="100 marks per subject", text="Internal assessment carries 40 marks and the external (semester-end) exam carries 60."),
                dict(title="Pass mark: 40", text="You pass a subject with a total of 40 or more out of 100."),
                dict(title="75% attendance", text="You need at least 75% attendance in a subject to be eligible for its exam."),
            ]),
            dict(type="table", heading="Grade scale", head=["Grade", "Total marks", "Meaning"], rows=[
                ["A+", "90 and above", "Outstanding"], ["A", "80 to 89", "Excellent"], ["B+", "70 to 79", "Very good"],
                ["B", "60 to 69", "Good"], ["C", "50 to 59", "Satisfactory"], ["D", "40 to 49", "Pass"], ["F", "Below 40", "Fail"]]),
            dict(type="table", heading="Semester IV theory exam timetable (B.Sc. Computer Science)", head=["Date", "Subject", "Time"], rows=[
                ["11 Jan 2027", "Cloud Computing", "10:00 to 13:00"], ["13 Jan 2027", "Database Management", "10:00 to 13:00"],
                ["15 Jan 2027", "Java Programming", "10:00 to 13:00"], ["18 Jan 2027", "Computer Networks", "10:00 to 13:00"],
                ["20 Jan 2027", "Software Engineering", "10:00 to 13:00"]],
                 note="Sample timetable. The final timetable is put up on the notice board."),
            dict(type="steps", heading="Before and after the exam", steps=[
                dict(title="Check your attendance", text="Sign in to the portal and make sure every subject is at 75% or above."),
                dict(title="Collect your hall ticket", text="Hall tickets are issued by the college office a week before the exams."),
                dict(title="See your results", text="Internal and external marks and your grade appear in the portal once entered."),
                dict(title="Ask about a re-check", text="If a mark looks wrong, contact the administrator within the notice period."),
            ]),
        ]),

    "scholarships": dict(
        title="Scholarship info",
        intro="Money should not stop a good student. Here is the help available, and how to ask for it.",
        sections=[
            dict(type="cards", heading="Scholarships and fee support", cards=[
                dict(title="Merit scholarship", text="For students with outstanding marks in the previous exam.",
                     meta=["Who: top rankers in each semester", "Benefit: partial fee waiver (sample)"], enquire="Scholarship: Merit"),
                dict(title="Need-based fee concession", text="For families who need support to continue studying.",
                     meta=["Who: income certificate required", "Benefit: fee concession (sample)"], enquire="Scholarship: Need-based"),
                dict(title="Sports and arts", text="For students who represent the college in sports or cultural events.",
                     meta=["Who: district, state or national participants", "Benefit: fee concession (sample)"], enquire="Scholarship: Sports and arts"),
                dict(title="Government schemes", text="The college office helps eligible students find and apply for state and central scholarships.",
                     meta=["Who: depends on the scheme", "Help: forms, certificates, follow-up"], enquire="Scholarship: Government schemes"),
            ]),
            dict(type="steps", heading="How to apply", steps=[
                dict(title="Pick a scholarship", text="Read the criteria above or ask the college office."),
                dict(title="Collect your documents", text="Mark sheets, income or category certificate and a bank passbook copy."),
                dict(title="Submit the application", text="Hand it in at the office or send an enquiry through Contact us."),
                dict(title="Wait for the list", text="Selected students are announced on the notice board."),
            ]),
            dict(type="text", paras=["Amounts and criteria on this page are sample text for the mini project. Ask the college office for the real figures."]),
        ]),

    "careers": dict(
        title="Careers",
        intro="Join the team that keeps Nalanda Campus running and teaching.",
        sections=[
            dict(type="cards", heading="Open positions", cards=[
                dict(title="Assistant Professor, Computer Science", text="Teach programming, databases and cloud computing, and guide student projects.",
                     meta=["Full time", "Computer Science dept.", "Pune"], enquire="Career: Assistant Professor", cta="Apply"),
                dict(title="Lab Assistant", text="Set up and look after the computer labs and help students during practicals.",
                     meta=["Full time", "Computer labs", "Pune"], enquire="Career: Lab Assistant", cta="Apply"),
                dict(title="System Administrator", text="Look after the campus network, the database server and the student portal.",
                     meta=["Full time", "IT services", "Pune"], enquire="Career: System Administrator", cta="Apply"),
                dict(title="Admissions Counsellor", text="Guide students and parents through admissions, documents and scholarships.",
                     meta=["Full time", "Admissions office", "Pune"], enquire="Career: Admissions Counsellor", cta="Apply"),
            ]),
            dict(type="text", heading="How to apply", paras=[
                "Send your name, email and a short note about yourself through the Contact us form, and mention the position in the subject. "
                "The college will reply with the next steps. Positions on this page are sample listings."]),
        ]),

    "internships": dict(
        title="Internships",
        intro="Learn by doing real work on campus, with a certificate at the end.",
        sections=[
            dict(type="cards", heading="Current internships", cards=[
                dict(title="Cloud Support Intern", text="Help run the cloud-hosted student portal, check backups and handle user questions.",
                     meta=["8 weeks", "On campus", "Stipend: sample"], enquire="Internship: Cloud Support", cta="Apply"),
                dict(title="Web Developer Intern", text="Improve the college website and portal pages using HTML, CSS, JavaScript and Flask.",
                     meta=["8 weeks", "On campus or remote", "Stipend: sample"], enquire="Internship: Web Developer", cta="Apply"),
                dict(title="Database Intern", text="Clean and organise student data, write reports with SQL and test backups.",
                     meta=["6 weeks", "On campus", "Certificate"], enquire="Internship: Database", cta="Apply"),
                dict(title="Campus Ambassador", text="Represent the college at schools and events and help new students settle in.",
                     meta=["3 months", "Part time", "Certificate"], enquire="Internship: Campus Ambassador", cta="Apply"),
            ]),
            dict(type="steps", heading="How it works", steps=[
                dict(title="Apply", text="Send the Contact us form with the internship name in the subject."),
                dict(title="Short chat", text="A faculty member talks to you about your interests and skills."),
                dict(title="Start work", text="You get a mentor, a task list and a start date."),
                dict(title="Certificate", text="After the final review you receive an internship certificate."),
            ]),
        ]),

    "bootcamps": dict(
        title="Bootcamps",
        intro="Short, hands-on courses to build a skill in weeks, open to our students and to the public.",
        sections=[
            dict(type="cards", heading="Upcoming bootcamps", cards=[
                dict(title="Cloud Computing Essentials", text="Servers, storage, databases and deploying a web app to the cloud.",
                     meta=["4 weeks", "Weekends", "Next batch: Jan 2027", "Free for our students"], enquire="Bootcamp: Cloud Computing Essentials", cta="Register interest"),
                dict(title="Python and Flask", text="Build a working web application with a database from scratch.",
                     meta=["6 weeks", "Evenings", "Next batch: Feb 2027", "Free for our students"], enquire="Bootcamp: Python and Flask", cta="Register interest"),
                dict(title="SQL and Databases", text="Design tables, write queries and understand normalization with real data.",
                     meta=["3 weeks", "Weekends", "Next batch: Jan 2027", "Free for our students"], enquire="Bootcamp: SQL and Databases", cta="Register interest"),
                dict(title="Web Design Basics", text="HTML, CSS and a little JavaScript to make clean, responsive pages.",
                     meta=["4 weeks", "Evenings", "Next batch: Mar 2027", "Free for our students"], enquire="Bootcamp: Web Design Basics", cta="Register interest"),
            ]),
            dict(type="text", paras=["Dates, fees and durations are sample details. Register your interest and the college will confirm them."]),
        ]),

    "notices": dict(
        title="Notices",
        intro="Announcements from the college office. Check here before you come to campus.",
        sections=[
            dict(type="table", head=["Date", "Notice", "For"], rows=[
                ["11 Dec 2026", "Semester IV internal marks entry is open for faculty.", "Faculty"],
                ["08 Dec 2026", "Students with attendance below 75% should meet their class coordinator.", "Students"],
                ["05 Dec 2026", "Cloud Computing bootcamp registration opens for the January batch.", "Everyone"],
                ["01 Dec 2026", "Admissions are open for the 2026–27 batch of all programmes.", "Applicants"],
                ["28 Nov 2026", "Scholarship applications for the merit and need-based schemes are being accepted.", "Students"],
                ["25 Nov 2026", "Cloud Computing mini project viva schedule will be announced soon.", "Semester IV"],
                ["20 Nov 2026", "The college library will close at 18:00 during the exam period.", "Everyone"],
                ["15 Nov 2026", "Applications are invited for the Lab Assistant and System Administrator posts.", "Applicants"]]),
        ]),
}

EVENTS = [
    ("11", "Jan", "Semester IV exams begin", "Theory exams run through 20 January."),
    ("17", "Jan", "Cloud Computing bootcamp", "First weekend batch. Register your interest."),
    ("26", "Jan", "Republic Day programme", "Flag hoisting and cultural events on campus."),
]

TILES = [
    ("🎓", "Admissions", "admissions", "Apply for 2026–27"),
    ("📝", "Exam info", "exams", "Rules, grades, timetable"),
    ("💰", "Scholarships", "scholarships", "Fee support for students"),
    ("💼", "Careers", "careers", "Join our team"),
    ("🧑‍💻", "Internships", "internships", "Learn by doing"),
    ("☁️", "Bootcamps", "bootcamps", "Skills in weeks"),
]
