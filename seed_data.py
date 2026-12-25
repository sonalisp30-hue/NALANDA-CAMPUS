"""Sample programmes and subjects for Nalanda Campus.

app.py adds any programme that is missing from the database when it starts. To change the sample
subjects, edit the lists below (5 subjects per semester, 6 semesters per programme).
A subject whose name ends in "Lab", or starts with "Project", "Major Project" or "Summer Internship",
is a Practical; everything else is Theory.
"""


def kind(name):
    practical = name.endswith("Lab") or name.startswith(("Project Work", "Major Project", "Summer Internship"))
    credits = 4 if "Project" in name else (2 if practical else 4)
    return ("Practical" if practical else "Theory"), credits


# (course_id, course_name, department, years, semesters, subject_id_prefix, six semesters of five subjects)
# C01 keeps the semester 4 subjects it already has (SUB01 to SUB05), so its semester 4 list is empty here.
CATALOG = [
    ("C01", "B.Sc. Computer Science", "Computer Science", 3, 6, "CS", [
        ["Programming in C", "Digital Electronics", "Discrete Mathematics", "Communication Skills", "C Programming Lab"],
        ["Data Structures", "Operating Systems", "Computer Organization", "Statistics", "Data Structures Lab"],
        ["Object Oriented Programming", "Design and Analysis of Algorithms", "Web Technologies", "Linux Administration", "Web Technologies Lab"],
        [],
        ["Artificial Intelligence", "Mobile App Development", "Information Security", "Data Mining", "Mobile App Development Lab"],
        ["Machine Learning", "Big Data Analytics", "Internet of Things", "Cyber Laws and Ethics", "Major Project"],
    ]),
    ("C02", "BBA (Bachelor of Business Administration)", "Management", 3, 6, "BBA", [
        ["Principles of Management", "Business Economics", "Financial Accounting", "Business Communication", "Business Mathematics"],
        ["Organisational Behaviour", "Business Statistics", "Cost Accounting", "Marketing Management", "Computer Applications in Business Lab"],
        ["Human Resource Management", "Financial Management", "Business Law", "Operations Management", "Business Research Methods"],
        ["Management Accounting", "Consumer Behaviour", "Entrepreneurship Development", "Banking and Insurance", "Business Ethics"],
        ["Strategic Management", "International Business", "Supply Chain Management", "Digital Marketing", "Summer Internship Report"],
        ["Project Management", "Corporate Governance", "Retail Management", "Business Analytics", "Major Project"],
    ]),
    ("C03", "BCA (Bachelor of Computer Applications)", "Computer Applications", 3, 6, "BCA", [
        ["Programming in C", "Digital Computer Fundamentals", "Mathematics for Computing", "English Communication", "C Programming Lab"],
        ["Data Structures", "Computer Organization and Architecture", "Discrete Mathematics", "Database Management", "Database Lab"],
        ["Object Oriented Programming with Java", "Operating Systems", "Computer Networks", "Software Engineering", "Java Lab"],
        ["Web Development", "Python Programming", "Design and Analysis of Algorithms", "Cloud Computing", "Web Development Lab"],
        ["Mobile Application Development", "Information Security", "Artificial Intelligence", "Data Analytics", "Mobile Application Lab"],
        ["Machine Learning", "Internet of Things", "Cyber Laws and Ethics", "Software Testing", "Major Project"],
    ]),
    ("C04", "B.Com. (Bachelor of Commerce)", "Commerce", 3, 6, "BCOM", [
        ["Financial Accounting", "Business Organisation", "Business Economics", "Business Communication", "Computer Skills for Commerce Lab"],
        ["Corporate Accounting", "Business Law", "Principles of Marketing", "Business Mathematics and Statistics", "Environmental Studies"],
        ["Cost Accounting", "Banking and Financial Services", "Income Tax Law", "Company Law", "E-Commerce"],
        ["Management Accounting", "Goods and Services Tax", "Auditing", "Financial Markets", "Entrepreneurship"],
        ["Advanced Accounting", "Financial Management", "Business Taxation", "Insurance", "Accounting Software Lab"],
        ["Investment Analysis", "International Trade", "Corporate Governance", "Research Methodology", "Project Work"],
    ]),
    ("C05", "B.Sc. Information Technology", "Information Technology", 3, 6, "BSIT", [
        ["Imperative Programming", "Digital Electronics", "Operating Systems", "Communication Skills", "Programming Lab"],
        ["Object Oriented Programming", "Microprocessor Architecture", "Database Management Systems", "Web Programming", "Web Programming Lab"],
        ["Python Programming", "Data Structures", "Computer Networks", "Applied Mathematics", "Python Lab"],
        ["Core Java", "Software Engineering", "Computer Graphics", "Cloud Fundamentals", "Java Lab"],
        ["Information Security", "Mobile Computing", "Data Analytics", "Artificial Intelligence", "Security Lab"],
        ["Cloud and Virtualisation", "Business Intelligence", "Internet of Things", "Cyber Laws", "Major Project"],
    ]),
]


def subjects_of(course):
    """Yield (subject_id, name, course_id, semester, credits, type) for every subject of one programme."""
    cid, prefix, plan = course[0], course[5], course[6]
    for sem, names in enumerate(plan, 1):
        for n, name in enumerate(names, 1):
            typ, credits = kind(name)
            yield f"{prefix}{sem}0{n}", name, cid, sem, credits, typ
