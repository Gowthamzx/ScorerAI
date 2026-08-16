from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "education-portal-demo-secret"

DB = Path(__file__).with_name("database.db")

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        roll_no TEXT,
        department TEXT,
        year TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT NOT NULL,
        teacher TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course_id INTEGER,
        attendance REAL,
        assignment REAL,
        exam REAL,
        FOREIGN KEY(student_id) REFERENCES students(id),
        FOREIGN KEY(course_id) REFERENCES courses(id)
    );
    """)

    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            [
                ("Arun Kumar", "student@demo.com", "student123", "student"),
                ("Dr. Priya", "teacher@demo.com", "teacher123", "teacher"),
                ("Admin User", "admin@demo.com", "admin123", "admin"),
                ("Ravi Kumar", "ravi@demo.com", "student123", "student"),
                ("Meena S", "meena@demo.com", "student123", "student"),
                ("Karthik P", "karthik@demo.com", "student123", "student"),
            ],
        )

        users = {r["email"]: r["id"] for r in conn.execute("SELECT id,email FROM users")}
        conn.executemany(
            "INSERT INTO students(user_id,roll_no,department,year) VALUES(?,?,?,?)",
            [
                (users["student@demo.com"], "23AIDS001", "AI & Data Science", "2nd Year"),
                (users["ravi@demo.com"], "23AIDS002", "AI & Data Science", "2nd Year"),
                (users["meena@demo.com"], "23AIDS003", "AI & Data Science", "2nd Year"),
                (users["karthik@demo.com"], "23AIDS004", "AI & Data Science", "2nd Year"),
            ],
        )

        conn.executemany(
            "INSERT INTO courses(name,code,teacher) VALUES(?,?,?)",
            [
                ("Data Structures", "CS201", "Dr. Priya"),
                ("Python Programming", "AD202", "Dr. Priya"),
                ("Database Systems", "AD203", "Mr. Arun"),
                ("Artificial Intelligence", "AI204", "Dr. Priya"),
            ],
        )

        students = {r["roll_no"]: r["id"] for r in conn.execute("SELECT id,roll_no FROM students")}
        courses = {r["code"]: r["id"] for r in conn.execute("SELECT id,code FROM courses")}
        conn.executemany(
            "INSERT INTO performance(student_id,course_id,attendance,assignment,exam) VALUES(?,?,?,?,?)",
            [
                (students["23AIDS001"], courses["CS201"], 72, 58, 52),
                (students["23AIDS001"], courses["AD202"], 88, 82, 79),
                (students["23AIDS001"], courses["AD203"], 81, 75, 72),
                (students["23AIDS001"], courses["AI204"], 90, 86, 84),

                (students["23AIDS002"], courses["CS201"], 61, 42, 45),
                (students["23AIDS002"], courses["AD202"], 73, 64, 58),
                (students["23AIDS002"], courses["AD203"], 70, 55, 52),
                (students["23AIDS002"], courses["AI204"], 82, 72, 68),

                (students["23AIDS003"], courses["CS201"], 91, 88, 86),
                (students["23AIDS003"], courses["AD202"], 94, 91, 92),
                (students["23AIDS003"], courses["AD203"], 89, 84, 88),
                (students["23AIDS003"], courses["AI204"], 92, 90, 91),

                (students["23AIDS004"], courses["CS201"], 68, 50, 49),
                (students["23AIDS004"], courses["AD202"], 76, 62, 61),
                (students["23AIDS004"], courses["AD203"], 74, 60, 57),
                (students["23AIDS004"], courses["AI204"], 79, 68, 66),
            ],
        )
    conn.commit()
    conn.close()

def calculate_grade(pct):
    if pct >= 90:
        return "O", "Outstanding", "grade-o"
    elif pct >= 80:
        return "A+", "Excellent", "grade-ap"
    elif pct >= 70:
        return "A", "Very Good", "grade-a"
    elif pct >= 60:
        return "B+", "Good", "grade-bp"
    elif pct >= 50:
        return "B", "Above Average", "grade-b"
    elif pct >= 40:
        return "C", "Pass", "grade-c"
    else:
        return "F", "Fail / At Risk", "grade-f"

def calculate_cgpa(pct):
    return round(min(10.0, max(0.0, pct / 9.5)), 2)

def enrich_course_row(r):
    row_dict = dict(r)
    att = float(row_dict.get("attendance") or 0)
    assign = float(row_dict.get("assignment") or 0)
    exam = float(row_dict.get("exam") or 0)
    
    # Weighted subject percentage: 20% Attendance + 30% Assignment + 50% Exam
    course_pct = round(0.20 * att + 0.30 * assign + 0.50 * exam, 1)
    grade, grade_label, grade_class = calculate_grade(course_pct)
    
    row_dict["course_pct"] = course_pct
    row_dict["grade"] = grade
    row_dict["grade_label"] = grade_label
    row_dict["grade_class"] = grade_class
    return row_dict

def ai_analysis(rows):
    if not rows:
        return {
            "overall": 0,
            "cgpa": 0.0,
            "grade": "N/A",
            "grade_label": "No Data",
            "grade_class": "grade-c",
            "attendance": 0,
            "assignment": 0,
            "exam": 0,
            "risk": "Low",
            "weak": "—",
            "weak_score": 0,
            "recommendations": ["No performance records available yet."],
        }

    attendance = sum(float(r["attendance"] or 0) for r in rows) / len(rows)
    assignment = sum(float(r["assignment"] or 0) for r in rows) / len(rows)
    exam = sum(float(r["exam"] or 0) for r in rows) / len(rows)
    overall = round(0.25 * attendance + 0.25 * assignment + 0.50 * exam, 1)
    cgpa = calculate_cgpa(overall)
    grade, grade_label, grade_class = calculate_grade(overall)

    weak_row = min(rows, key=lambda r: (float(r["assignment"] or 0) + float(r["exam"] or 0)) / 2)
    weak_score = round((float(weak_row["assignment"] or 0) + float(weak_row["exam"] or 0)) / 2, 1)
    weak_name = weak_row.get("name", "Unknown Course")

    risk_score = 0
    if attendance < 75: risk_score += 2
    if assignment < 60: risk_score += 1
    if exam < 50: risk_score += 2
    elif exam < 65: risk_score += 1
    if overall < 55: risk_score += 2

    risk = "High" if risk_score >= 4 else ("Medium" if risk_score >= 2 else "Low")

    recs = []
    if attendance < 75:
        recs.append(f"Attendance is at {round(attendance)}%. Attend the next {max(1, round((75 - attendance) * 0.4))} lectures to cross the mandatory 75% threshold.")
    if assignment < 60:
        recs.append("Assignment average is below 60%. Submit pending lab exercises and problem sets weekly.")
    if weak_score < 65:
        recs.append(f"Priority focus on '{weak_name}' (Current score: {weak_score}%). Schedule review sessions with the instructor.")
    if exam < 60:
        recs.append("Exam average is below 60%. Practice mock exam questions and revise high-weightage topics.")
    if overall >= 85:
        recs.append("Outstanding academic performance! Maintain this consistency to achieve top percentile honors.")
    elif not recs:
        recs.append("Good academic pace. Continue regular revision and target 85%+ in upcoming assessments.")

    return {
        "overall": overall,
        "cgpa": cgpa,
        "grade": grade,
        "grade_label": grade_label,
        "grade_class": grade_class,
        "attendance": round(attendance, 1),
        "assignment": round(assignment, 1),
        "exam": round(exam, 1),
        "risk": risk,
        "weak": weak_name,
        "weak_score": weak_score,
        "recommendations": recs,
    }

def student_data(student_id):
    conn = get_db()
    rows = conn.execute("""
        SELECT p.*, c.name, c.code, c.teacher
        FROM performance p
        JOIN courses c ON c.id = p.course_id
        WHERE p.student_id=?
        ORDER BY c.id
    """, (student_id,)).fetchall()
    conn.close()
    return [enrich_course_row(r) for r in rows]

@app.route("/")
def home():
    conn = get_db()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()
    return render_template("index.html", courses=courses)

@app.route("/courses")
def courses():
    conn = get_db()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()
    return render_template("courses.html", courses=courses)

@app.route("/calculator", methods=["GET", "POST"])
def calculator():
    result = None
    subjects_data = []

    if request.method == "POST":
        subject_names = request.form.getlist("subject_name[]")
        marks_obtained_list = request.form.getlist("marks_obtained[]")
        max_marks_list = request.form.getlist("max_marks[]")

        total_obtained = 0.0
        total_max = 0.0
        parsed_subjects = []

        for name, obt_str, max_str in zip(subject_names, marks_obtained_list, max_marks_list):
            if not name.strip():
                continue
            try:
                obt = float(obt_str) if obt_str.strip() else 0.0
                max_m = float(max_str) if max_str.strip() else 100.0
            except ValueError:
                obt = 0.0
                max_m = 100.0

            max_m = max(1.0, max_m)  # Avoid division by zero
            obt = max(0.0, min(obt, max_m))  # Clamp between 0 and max_m
            pct = round((obt / max_m) * 100, 2)
            grd, grd_lbl, grd_cls = calculate_grade(pct)

            parsed_subjects.append({
                "name": name.strip(),
                "obtained": obt,
                "max_marks": max_m,
                "percentage": pct,
                "grade": grd,
                "grade_label": grd_lbl,
                "grade_class": grd_cls
            })
            total_obtained += obt
            total_max += max_m

        if total_max > 0 and parsed_subjects:
            overall_pct = round((total_obtained / total_max) * 100, 2)
            overall_grade, grade_label, grade_class = calculate_grade(overall_pct)
            cgpa = calculate_cgpa(overall_pct)

            # AI Recommendations based on the entered marks
            weakest = min(parsed_subjects, key=lambda s: s["percentage"])
            strongest = max(parsed_subjects, key=lambda s: s["percentage"])

            ai_insights = []
            if overall_pct >= 90:
                ai_insights.append("Outstanding academic performance! You have demonstrated exceptional mastery across subjects.")
            elif overall_pct >= 75:
                ai_insights.append(f"Great overall score ({overall_pct}%). Strongest subject is {strongest['name']} ({strongest['percentage']}%).")
            elif overall_pct >= 50:
                ai_insights.append(f"Moderate performance ({overall_pct}%). Focused practice in weaker areas will boost your total score significantly.")
            else:
                ai_insights.append(f"Academic Alert: Current percentage ({overall_pct}%) is in the at-risk zone. Immediate remediation recommended.")

            if weakest["percentage"] < 60:
                ai_insights.append(f"Priority Focus Needed: '{weakest['name']}' has your lowest score ({weakest['percentage']}%). Allocate at least 4 extra hours per week.")

            result = {
                "total_obtained": round(total_obtained, 1),
                "total_max": round(total_max, 1),
                "percentage": overall_pct,
                "grade": overall_grade,
                "grade_label": grade_label,
                "grade_class": grade_class,
                "cgpa": cgpa,
                "status": "Passed" if overall_pct >= 40 else "Needs Improvement",
                "weakest": weakest,
                "strongest": strongest,
                "ai_insights": ai_insights,
                "subjects": parsed_subjects
            }
            subjects_data = parsed_subjects
    else:
        # Default sample subjects for easy first look
        subjects_data = [
            {"name": "Data Structures", "obtained": 82, "max_marks": 100, "percentage": 82.0, "grade": "A+", "grade_label": "Excellent", "grade_class": "grade-ap"},
            {"name": "Python Programming", "obtained": 88, "max_marks": 100, "percentage": 88.0, "grade": "A+", "grade_label": "Excellent", "grade_class": "grade-ap"},
            {"name": "Database Systems", "obtained": 74, "max_marks": 100, "percentage": 74.0, "grade": "A", "grade_label": "Very Good", "grade_class": "grade-a"},
            {"name": "Artificial Intelligence", "obtained": 91, "max_marks": 100, "percentage": 91.0, "grade": "O", "grade_label": "Outstanding", "grade_class": "grade-o"},
            {"name": "Discrete Mathematics", "obtained": 68, "max_marks": 100, "percentage": 68.0, "grade": "B+", "grade_label": "Good", "grade_class": "grade-bp"},
        ]

    return render_template("calculator.html", result=result, subjects_data=subjects_data)

@app.route("/update_marks", methods=["POST"])
def update_marks():
    if session.get("role") not in ["teacher", "admin"]:
        flash("Unauthorized access.")
        return redirect(url_for("login"))

    student_id = request.form.get("student_id")
    course_id = request.form.get("course_id")
    attendance = request.form.get("attendance", "0").strip()
    assignment = request.form.get("assignment", "0").strip()
    exam = request.form.get("exam", "0").strip()

    try:
        att = max(0.0, min(100.0, float(attendance)))
        assign = max(0.0, min(100.0, float(assignment)))
        ex = max(0.0, min(100.0, float(exam)))
    except ValueError:
        flash("Invalid numbers entered for marks.")
        return redirect(url_for(f"{session['role']}_dashboard"))

    conn = get_db()
    # Check if student and course exist
    student = conn.execute("SELECT s.*, u.name FROM students s JOIN users u ON u.id=s.user_id WHERE s.id=?", (student_id,)).fetchone()
    course = conn.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()

    if not student or not course:
        flash("Selected student or course not found.")
        conn.close()
        return redirect(url_for(f"{session['role']}_dashboard"))

    # Check if record exists in performance
    existing = conn.execute(
        "SELECT id FROM performance WHERE student_id=? AND course_id=?",
        (student_id, course_id)
    ).fetchone()

    if existing:
        conn.execute("""
            UPDATE performance
            SET attendance=?, assignment=?, exam=?
            WHERE id=?
        """, (att, assign, ex, existing["id"]))
    else:
        conn.execute("""
            INSERT INTO performance (student_id, course_id, attendance, assignment, exam)
            VALUES (?, ?, ?, ?, ?)
        """, (student_id, course_id, att, assign, ex))

    conn.commit()
    conn.close()

    # Calculate preview percentage for feedback
    calculated_pct = round(0.20 * att + 0.30 * assign + 0.50 * ex, 1)
    grade, _, _ = calculate_grade(calculated_pct)
    flash(f"Successfully recorded marks for {student['name']} in {course['name']}! Computed Score: {calculated_pct}% (Grade {grade})")

    return redirect(url_for(f"{session['role']}_dashboard"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE email=? AND password=?", (email, password)
        ).fetchone()
        conn.close()
        if user:
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for(f"{user['role']}_dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

def require_role(role):
    return session.get("role") == role

@app.route("/student")
def student_dashboard():
    if not require_role("student"):
        return redirect(url_for("login"))
    conn = get_db()
    student = conn.execute(
        "SELECT s.* FROM students s WHERE s.user_id=?", (session["user_id"],)
    ).fetchone()
    if not student:
        conn.close()
        flash("Student profile not found.")
        return redirect(url_for("home"))

    rows = student_data(student["id"])
    analysis = ai_analysis(rows)
    conn.close()
    return render_template("student.html", student=student, rows=rows, analysis=analysis)

@app.route("/teacher")
def teacher_dashboard():
    if not require_role("teacher"):
        return redirect(url_for("login"))
    conn = get_db()
    students_list = conn.execute("""
        SELECT s.id, s.roll_no, s.department, s.year, u.name, u.email
        FROM students s
        JOIN users u ON u.id=s.user_id
        ORDER BY s.roll_no
    """).fetchall()

    courses_list = conn.execute("SELECT * FROM courses ORDER BY name").fetchall()

    rows = conn.execute("""
        SELECT s.id, s.roll_no, u.name,
               ROUND(AVG(p.attendance), 1) attendance,
               ROUND(AVG(p.assignment), 1) assignment,
               ROUND(AVG(p.exam), 1) exam,
               COUNT(p.id) enrolled_courses
        FROM students s
        JOIN users u ON u.id=s.user_id
        LEFT JOIN performance p ON p.student_id=s.id
        GROUP BY s.id
        ORDER BY u.name
    """).fetchall()

    risk_rows = []
    for r in rows:
        student_courses = conn.execute("""
            SELECT p.*, c.name, c.code
            FROM performance p
            JOIN courses c ON c.id=p.course_id
            WHERE p.student_id=?
            ORDER BY c.id
        """, (r["id"],)).fetchall()
        enriched_courses = [enrich_course_row(sc) for sc in student_courses]

        fake = [{"name": "Overall", "attendance": r["attendance"] or 0,
                 "assignment": r["assignment"] or 0, "exam": r["exam"] or 0}]
        a = ai_analysis(fake)
        risk_rows.append({
            **dict(r),
            "overall": a["overall"],
            "cgpa": a["cgpa"],
            "grade": a["grade"],
            "grade_label": a["grade_label"],
            "grade_class": a["grade_class"],
            "risk": a["risk"],
            "courses_data": enriched_courses
        })

    conn.close()
    return render_template(
        "teacher.html",
        rows=risk_rows,
        students=students_list,
        courses=courses_list
    )

@app.route("/admin")
def admin_dashboard():
    if not require_role("admin"):
        return redirect(url_for("login"))
    conn = get_db()
    students_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    teachers_count = conn.execute("SELECT COUNT(*) FROM users WHERE role='teacher'").fetchone()[0]
    course_count = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    avg_att = round(conn.execute("SELECT AVG(attendance) FROM performance").fetchone()[0] or 0, 1)
    avg_assign = round(conn.execute("SELECT AVG(assignment) FROM performance").fetchone()[0] or 0, 1)
    avg_exam = round(conn.execute("SELECT AVG(exam) FROM performance").fetchone()[0] or 0, 1)
    
    # Institution overall percentage calculation
    overall_inst_pct = round(0.25 * avg_att + 0.25 * avg_assign + 0.50 * avg_exam, 1)
    inst_grade, _, inst_grade_class = calculate_grade(overall_inst_pct)

    students_list = conn.execute("""
        SELECT s.id, s.roll_no, u.name
        FROM students s
        JOIN users u ON u.id=s.user_id
        ORDER BY s.roll_no
    """).fetchall()

    courses_list = conn.execute("SELECT * FROM courses ORDER BY name").fetchall()

    conn.close()
    return render_template(
        "admin.html",
        students=students_count,
        teachers=teachers_count,
        course_count=course_count,
        avg_att=avg_att,
        avg_assign=avg_assign,
        avg_exam=avg_exam,
        overall_inst_pct=overall_inst_pct,
        inst_grade=inst_grade,
        inst_grade_class=inst_grade_class,
        students_list=students_list,
        courses=courses_list
    )

@app.route("/contact")
def contact():
    return render_template("contact.html")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)



