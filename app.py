from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
app.secret_key = "education-portal-demo-secret"

DB = Path(__file__).with_name("database.db")

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON")
    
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
        roll_no TEXT UNIQUE,
        department TEXT,
        year TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        teacher TEXT NOT NULL,
        category TEXT DEFAULT 'Computer Science',
        description TEXT DEFAULT '',
        credits INTEGER DEFAULT 4,
        schedule TEXT DEFAULT 'Mon/Wed 10:00 AM - 11:30 AM',
        syllabus TEXT DEFAULT '',
        rating REAL DEFAULT 4.8
    );

    CREATE TABLE IF NOT EXISTS performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER,
        course_id INTEGER,
        attendance REAL DEFAULT 80,
        assignment REAL DEFAULT 75,
        exam REAL DEFAULT 75,
        FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
        FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
        UNIQUE(student_id, course_id)
    );

    CREATE TABLE IF NOT EXISTS assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER,
        title TEXT NOT NULL,
        description TEXT,
        due_date TEXT,
        max_marks REAL DEFAULT 100,
        created_by TEXT,
        FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS assignment_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assignment_id INTEGER,
        student_id INTEGER,
        submission_text TEXT,
        submitted_at TEXT,
        status TEXT DEFAULT 'Submitted',
        grade REAL,
        feedback TEXT,
        FOREIGN KEY(assignment_id) REFERENCES assignments(id) ON DELETE CASCADE,
        FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
        UNIQUE(assignment_id, student_id)
    );

    CREATE TABLE IF NOT EXISTS exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER,
        title TEXT NOT NULL,
        duration_mins INTEGER DEFAULT 15,
        total_marks REAL DEFAULT 100,
        FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS exam_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER,
        question TEXT NOT NULL,
        opt_a TEXT NOT NULL,
        opt_b TEXT NOT NULL,
        opt_c TEXT NOT NULL,
        opt_d TEXT NOT NULL,
        correct_opt TEXT NOT NULL,
        FOREIGN KEY(exam_id) REFERENCES exams(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS exam_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        exam_id INTEGER,
        student_id INTEGER,
        score REAL,
        max_score REAL,
        percentage REAL,
        completed_at TEXT,
        FOREIGN KEY(exam_id) REFERENCES exams(id) ON DELETE CASCADE,
        FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS announcements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        date TEXT NOT NULL,
        category TEXT DEFAULT 'General'
    );

    CREATE TABLE IF NOT EXISTS contact_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    # Check if courses table has new columns (for backward compatibility)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(courses)")
    cols = [row[1] for row in cursor.fetchall()]
    if "category" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN category TEXT DEFAULT 'Computer Science'")
    if "description" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN description TEXT DEFAULT ''")
    if "credits" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN credits INTEGER DEFAULT 4")
    if "schedule" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN schedule TEXT DEFAULT 'Mon/Wed 10:00 AM - 11:30 AM'")
    if "syllabus" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN syllabus TEXT DEFAULT ''")
    if "rating" not in cols:
        cursor.execute("ALTER TABLE courses ADD COLUMN rating REAL DEFAULT 4.8")

    # Seed base users if empty
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            [
                ("Arun Kumar", "student@demo.com", "student123", "student"),
                ("Dr. Priya Sharma", "teacher@demo.com", "teacher123", "teacher"),
                ("Admin User", "admin@demo.com", "admin123", "admin"),
                ("Ravi Kumar", "ravi@demo.com", "student123", "student"),
                ("Meena S", "meena@demo.com", "student123", "student"),
                ("Karthik P", "karthik@demo.com", "student123", "student"),
                ("Prof. Michael Vance", "vance@demo.com", "teacher123", "teacher"),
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

        courses_seed = [
            (
                "Data Structures & Algorithms", "CS201", "Dr. Priya Sharma", "Computer Science",
                "Master core concepts of trees, graphs, sorting algorithms, and algorithm complexity with real-world implementation.",
                4, "Mon/Wed 09:30 AM - 11:00 AM",
                "Module 1: Asymptotic Analysis & Recursion; Module 2: Linear Data Structures (Stacks, Queues, Linked Lists); Module 3: Trees & Binary Search Trees; Module 4: Graph Traversals (BFS, DFS, Dijkstra); Module 5: Dynamic Programming & Greedy Algorithms.",
                4.9
            ),
            (
                "Python Programming & Applied AI", "AD202", "Dr. Priya Sharma", "AI & ML",
                "From advanced Python constructs to building intelligent agents, NumPy/Pandas manipulation, and PyTorch essentials.",
                4, "Tue/Thu 10:00 AM - 11:30 AM",
                "Module 1: Python Advanced Idioms & OOP; Module 2: Vectorized Computing with NumPy & Pandas; Module 3: Data Visualization; Module 4: Machine Learning Fundamentals (Regression, Classification); Module 5: Neural Networks with PyTorch.",
                4.8
            ),
            (
                "Relational & Distributed Databases", "AD203", "Prof. Michael Vance", "Data Science",
                "Relational design, normalization, query optimization, indexing, and modern distributed NoSQL paradigms.",
                3, "Mon/Fri 02:00 PM - 03:30 PM",
                "Module 1: Relational Algebra & SQL; Module 2: Normalization (1NF to BCNF); Module 3: Query Execution & Indexing (B-Trees); Module 4: Transaction Processing & ACID; Module 5: Distributed NoSQL Systems (MongoDB, Cassandra).",
                4.7
            ),
            (
                "Artificial Intelligence & Heuristics", "AI204", "Dr. Priya Sharma", "AI & ML",
                "Heuristic search strategies, adversarial game trees, knowledge representation, Bayesian reasoning, and ethics.",
                4, "Wed/Fri 11:30 AM - 01:00 PM",
                "Module 1: State Space Search & A* Search; Module 2: Adversarial Search & Minimax; Module 3: Constraint Satisfaction Problems; Module 4: Probabilistic Reasoning & Bayes Nets; Module 5: Reinforcement Learning & Ethics.",
                5.0
            ),
        ]
        conn.executemany(
            "INSERT INTO courses(name,code,teacher,category,description,credits,schedule,syllabus,rating) VALUES(?,?,?,?,?,?,?,?,?)",
            courses_seed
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

    # Seed Sample Announcements if empty
    if conn.execute("SELECT COUNT(*) FROM announcements").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO announcements(title, content, date, category) VALUES(?,?,?,?)",
            [
                ("Mid-Semester Examinations Schedule Released", "The timetable for Semester 4 Mid-Term Examinations is now live. Ensure attendance requirements are met before exam week.", "Oct 24, 2026", "Exam"),
                ("AI Hackathon 2026 Registrations Open", "Join the annual inter-collegiate Scorer AI Innovation Hackathon. Submissions open for teams of up to 4 students.", "Oct 20, 2026", "Event"),
                ("Library Digital Research Databases Access", "IEEE Xplore and ACM Digital Library subscriptions have been renewed. Access available via student portal credentials.", "Oct 15, 2026", "Academic"),
            ]
        )

    # Seed Sample Assignments if empty
    if conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 0:
        course_cs = conn.execute("SELECT id FROM courses WHERE code='CS201'").fetchone()
        course_py = conn.execute("SELECT id FROM courses WHERE code='AD202'").fetchone()
        course_ai = conn.execute("SELECT id FROM courses WHERE code='AI204'").fetchone()

        if course_cs and course_py and course_ai:
            conn.executemany(
                "INSERT INTO assignments(course_id, title, description, due_date, max_marks, created_by) VALUES(?,?,?,?,?,?)",
                [
                    (course_cs["id"], "Assignment 1: Balanced BST & AVL Trees", "Implement an AVL Tree class in Python/C++ with left/right rotation methods and balance factor checks.", "Nov 10, 2026", 100, "Dr. Priya Sharma"),
                    (course_py["id"], "Assignment 2: Vectorized Data Wrangling", "Use Pandas and NumPy to clean and aggregate a dataset of 100,000 academic performance records.", "Nov 15, 2026", 100, "Dr. Priya Sharma"),
                    (course_ai["id"], "Assignment 3: A* Pathfinding Visualizer", "Implement A* heuristic search algorithm on a 20x20 grid comparing Manhattan vs Euclidean heuristics.", "Nov 20, 2026", 100, "Dr. Priya Sharma"),
                ]
            )

    # Seed Sample Online Exams & Questions if empty
    if conn.execute("SELECT COUNT(*) FROM exams").fetchone()[0] == 0:
        courses_all = conn.execute("SELECT id, name, code FROM courses").fetchall()
        for c in courses_all:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO exams(course_id, title, duration_mins, total_marks) VALUES(?,?,?,?)",
                (c["id"], f"{c['name']} - Mid-Semester Online Quiz", 15, 100)
            )
            exam_id = cursor.lastrowid

            if "CS201" in c["code"]:
                questions = [
                    (exam_id, "What is the worst-case time complexity of searching in an AVL Tree?", "O(N)", "O(log N)", "O(N log N)", "O(1)", "B"),
                    (exam_id, "Which data structure follows the First-In, First-Out (FIFO) principle?", "Stack", "Queue", "Binary Heap", "Priority Queue", "B"),
                    (exam_id, "What is the average time complexity of QuickSort?", "O(N^2)", "O(N)", "O(N log N)", "O(log N)", "C"),
                    (exam_id, "Which graph traversal algorithm uses a Queue?", "Depth-First Search (DFS)", "Breadth-First Search (BFS)", "Bellman-Ford", "Topological Sort", "B"),
                ]
            elif "AD202" in c["code"]:
                questions = [
                    (exam_id, "In Python, which built-in function returns the memory identifier of an object?", "type()", "id()", "hash()", "loc()", "B"),
                    (exam_id, "Which NumPy function creates an array of evenly spaced numbers over a specified interval?", "np.arange()", "np.linspace()", "np.zeros()", "np.eye()", "B"),
                    (exam_id, "What is the output of `bool([])` in Python?", "True", "False", "None", "TypeError", "B"),
                    (exam_id, "Which pandas method is used to remove missing values from a DataFrame?", "df.drop_na()", "df.dropna()", "df.remove_null()", "df.clean()", "B"),
                ]
            elif "AD203" in c["code"]:
                questions = [
                    (exam_id, "Which normal form eliminates partial functional dependencies?", "1NF", "2NF", "3NF", "BCNF", "B"),
                    (exam_id, "In relational algebra, which operator performs row filtering?", "Projection (π)", "Selection (σ)", "Cartesian Product (×)", "Join (⨝)", "B"),
                    (exam_id, "What does the 'I' in ACID transaction properties stand for?", "Integrity", "Isolation", "Immutability", "Indexing", "B"),
                    (exam_id, "Which SQL command is used to remove a table structure completely?", "DELETE", "DROP", "TRUNCATE", "ALTER", "B"),
                ]
            else:
                questions = [
                    (exam_id, "What heuristic guarantees admissibility in A* search if never overestimating?", "Monotonic heuristic", "Admissible heuristic", "Greedy heuristic", "Dynamic heuristic", "B"),
                    (exam_id, "Which algorithm is commonly used for two-player zero-sum games?", "Minimax", "Dijkstra", "Q-Learning", "K-Means", "A"),
                    (exam_id, "In a Constraint Satisfaction Problem (CSP), what does AC-3 achieve?", "Full Solution", "Arc Consistency", "Global Optimality", "Feature Selection", "B"),
                    (exam_id, "What is the term for an agent that selects actions maximizing expected utility?", "Rational Agent", "Reflex Agent", "Goal Agent", "Model Agent", "A"),
                ]
            conn.executemany(
                "INSERT INTO exam_questions(exam_id, question, opt_a, opt_b, opt_c, opt_d, correct_opt) VALUES(?,?,?,?,?,?,?)",
                questions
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
        SELECT p.*, c.name, c.code, c.teacher, c.category
        FROM performance p
        JOIN courses c ON c.id = p.course_id
        WHERE p.student_id=?
        ORDER BY c.id
    """, (student_id,)).fetchall()
    conn.close()
    return [enrich_course_row(r) for r in rows]

# ==========================================
# PUBLIC ROUTES
# ==========================================

@app.route("/")
def home():
    conn = get_db()
    courses = conn.execute("SELECT * FROM courses ORDER BY rating DESC LIMIT 4").fetchall()
    announcements = conn.execute("SELECT * FROM announcements ORDER BY id DESC LIMIT 3").fetchall()
    teachers = conn.execute("SELECT name, email FROM users WHERE role='teacher' LIMIT 4").fetchall()
    conn.close()
    return render_template("index.html", courses=courses, announcements=announcements, teachers=teachers)

@app.route("/courses")
def courses():
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip().lower()
    
    conn = get_db()
    query = "SELECT * FROM courses WHERE 1=1"
    params = []
    
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (LOWER(name) LIKE ? OR LOWER(code) LIKE ? OR LOWER(teacher) LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        
    query += " ORDER BY rating DESC"
    courses_list = conn.execute(query, params).fetchall()
    
    # Get distinct categories for filter buttons
    categories = [row["category"] for row in conn.execute("SELECT DISTINCT category FROM courses").fetchall() if row["category"]]
    conn.close()
    
    return render_template("courses.html", courses=courses_list, categories=categories, selected_category=category, search_query=search)

@app.route("/course/<int:course_id>")
def course_details(course_id):
    conn = get_db()
    course = conn.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
    if not course:
        conn.close()
        flash("Course not found.")
        return redirect(url_for("courses"))
    
    # Check if logged in student is enrolled
    is_enrolled = False
    if session.get("role") == "student":
        student = conn.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
        if student:
            perf = conn.execute("SELECT id FROM performance WHERE student_id=? AND course_id=?", (student["id"], course_id)).fetchone()
            is_enrolled = perf is not None
            
    # Get assignments for this course
    assignments = conn.execute("SELECT * FROM assignments WHERE course_id=? ORDER BY id DESC", (course_id,)).fetchall()
    conn.close()
    
    syllabus_modules = [m.strip() for m in course["syllabus"].split(";") if m.strip()] if course["syllabus"] else []
    return render_template("course_details.html", course=course, is_enrolled=is_enrolled, syllabus_modules=syllabus_modules, assignments=assignments)

@app.route("/course/<int:course_id>/enroll", methods=["POST"])
def enroll_course(course_id):
    if session.get("role") != "student":
        flash("Please sign in as a student to enroll in courses.")
        return redirect(url_for("login"))
    
    conn = get_db()
    student = conn.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    if not student:
        conn.close()
        flash("Student profile not found.")
        return redirect(url_for("home"))
    
    existing = conn.execute("SELECT id FROM performance WHERE student_id=? AND course_id=?", (student["id"], course_id)).fetchone()
    if existing:
        flash("You are already enrolled in this course.")
    else:
        conn.execute("INSERT INTO performance(student_id, course_id, attendance, assignment, exam) VALUES(?,?,?,?,?)",
                     (student["id"], course_id, 85.0, 75.0, 70.0))
        conn.commit()
        flash("🎉 Successfully enrolled in course!")
        
    conn.close()
    return redirect(url_for("course_details", course_id=course_id))

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        
        if not name or not email or not message:
            flash("Please fill in all required contact form fields.")
        else:
            conn = get_db()
            conn.execute(
                "INSERT INTO contact_messages(name, email, subject, message, created_at) VALUES(?,?,?,?,?)",
                (name, email, subject, message, datetime.now().strftime("%b %d, %Y %I:%M %p"))
            )
            conn.commit()
            conn.close()
            flash("✓ Thank you! Your message has been sent to Scorer AI Academic Support.")
            return redirect(url_for("contact"))
            
    return render_template("contact.html")

# ==========================================
# AUTHENTICATION & PROFILE
# ==========================================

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
            session["email"] = user["email"]
            flash(f"Welcome back, {user['name']}!")
            return redirect(url_for(f"{user['role']}_dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")
        
        roll_no = request.form.get("roll_no", "").strip()
        department = request.form.get("department", "AI & Data Science")
        year = request.form.get("year", "1st Year")
        
        if not name or not email or not password:
            flash("Please fill in all required fields.")
            return render_template("register.html")
            
        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if existing:
            conn.close()
            flash("An account with this email already exists. Please login.")
            return redirect(url_for("login"))
            
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users(name, email, password, role) VALUES(?,?,?,?)", (name, email, password, role))
        user_id = cursor.lastrowid
        
        if role == "student":
            if not roll_no:
                roll_no = f"24{department[:2].upper()}{user_id:03d}"
            cursor.execute("INSERT INTO students(user_id, roll_no, department, year) VALUES(?,?,?,?)",
                           (user_id, roll_no, department, year))
            student_id = cursor.lastrowid
            
            # Automatically enroll new student in default courses
            courses = conn.execute("SELECT id FROM courses LIMIT 3").fetchall()
            for c in courses:
                cursor.execute("INSERT INTO performance(student_id, course_id, attendance, assignment, exam) VALUES(?,?,?,?,?)",
                               (student_id, c["id"], 80.0, 75.0, 70.0))
                               
        conn.commit()
        conn.close()
        
        session["user_id"] = user_id
        session["name"] = name
        session["role"] = role
        session["email"] = email
        flash("✓ Account created successfully! Welcome to Scorer AI.")
        return redirect(url_for(f"{role}_dashboard"))
        
    return render_template("register.html")

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))
        
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    student = None
    if user["role"] == "student":
        student = conn.execute("SELECT * FROM students WHERE user_id=?", (user["id"],)).fetchone()
        
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        new_password = request.form.get("password", "").strip()
        
        if name:
            if new_password:
                conn.execute("UPDATE users SET name=?, password=? WHERE id=?", (name, new_password, user["id"]))
            else:
                conn.execute("UPDATE users SET name=? WHERE id=?", (name, user["id"]))
                
            if user["role"] == "student":
                dept = request.form.get("department", "").strip()
                yr = request.form.get("year", "").strip()
                conn.execute("UPDATE students SET department=?, year=? WHERE user_id=?", (dept, yr, user["id"]))
                
            conn.commit()
            session["name"] = name
            flash("✓ Profile details updated successfully.")
            conn.close()
            return redirect(url_for("profile"))
            
    conn.close()
    return render_template("profile.html", user=user, student=student)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

def require_role(role):
    return session.get("role") == role

# ==========================================
# LMS: ASSIGNMENTS & ONLINE EXAMS
# ==========================================

@app.route("/assignments/create", methods=["POST"])
def create_assignment():
    if session.get("role") not in ["teacher", "admin"]:
        flash("Unauthorized.")
        return redirect(url_for("login"))
        
    course_id = request.form.get("course_id")
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    due_date = request.form.get("due_date", "").strip()
    max_marks = request.form.get("max_marks", "100")
    
    if not course_id or not title:
        flash("Please enter course and assignment title.")
        return redirect(url_for("teacher_dashboard"))
        
    conn = get_db()
    conn.execute(
        "INSERT INTO assignments(course_id, title, description, due_date, max_marks, created_by) VALUES(?,?,?,?,?,?)",
        (course_id, title, description, due_date, float(max_marks or 100), session.get("name", "Faculty"))
    )
    conn.commit()
    conn.close()
    flash(f"✓ New assignment '{title}' published successfully!")
    return redirect(url_for("teacher_dashboard"))

@app.route("/assignments/<int:assignment_id>/submit", methods=["POST"])
def submit_assignment(assignment_id):
    if session.get("role") != "student":
        flash("Only enrolled students can submit assignments.")
        return redirect(url_for("login"))
        
    submission_text = request.form.get("submission_text", "").strip()
    if not submission_text:
        flash("Please enter your solution or response before submitting.")
        return redirect(url_for("student_dashboard"))
        
    conn = get_db()
    student = conn.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    assignment = conn.execute("SELECT a.*, c.name as course_name FROM assignments a JOIN courses c ON c.id=a.course_id WHERE a.id=?", (assignment_id,)).fetchone()
    
    if not student or not assignment:
        conn.close()
        flash("Submission error: Invalid assignment or student record.")
        return redirect(url_for("student_dashboard"))
        
    # AI Automated Review & Heuristic Feedback
    word_count = len(submission_text.split())
    if word_count > 60:
        simulated_score = 90.0
        feedback = "✦ AI Feedback: Comprehensive solution with excellent conceptual depth and structural clarity."
    elif word_count > 25:
        simulated_score = 78.0
        feedback = "✦ AI Feedback: Good foundation. Consider adding more implementation details or edge-case analyses."
    else:
        simulated_score = 65.0
        feedback = "✦ AI Feedback: Brief submission. We recommend expanding on problem solving steps to maximize points."
        
    existing = conn.execute("SELECT id FROM assignment_submissions WHERE assignment_id=? AND student_id=?", (assignment_id, student["id"])).fetchone()
    if existing:
        conn.execute("""
            UPDATE assignment_submissions 
            SET submission_text=?, submitted_at=?, status='Resubmitted', grade=?, feedback=?
            WHERE id=?
        """, (submission_text, datetime.now().strftime("%b %d, %Y %I:%M %p"), simulated_score, feedback, existing["id"]))
    else:
        conn.execute("""
            INSERT INTO assignment_submissions(assignment_id, student_id, submission_text, submitted_at, status, grade, feedback)
            VALUES(?,?,?,?,?,?,?)
        """, (assignment_id, student["id"], submission_text, datetime.now().strftime("%b %d, %Y %I:%M %p"), "Graded", simulated_score, feedback))
        
    # Update performance average for assignments
    conn.execute("""
        UPDATE performance 
        SET assignment = ROUND((assignment * 0.7) + (? * 0.3), 1)
        WHERE student_id=? AND course_id=?
    """, (simulated_score, student["id"], assignment["course_id"]))
    
    conn.commit()
    conn.close()
    flash(f"✓ Assignment submitted & evaluated! AI Score: {simulated_score}%")
    return redirect(url_for("student_dashboard"))

@app.route("/exam/<int:course_id>", methods=["GET", "POST"])
def online_exam(course_id):
    if session.get("role") != "student":
        flash("Please log in as a student to take online exams.")
        return redirect(url_for("login"))
        
    conn = get_db()
    course = conn.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
    exam = conn.execute("SELECT * FROM exams WHERE course_id=?", (course_id,)).fetchone()
    student = conn.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    
    if not course or not exam or not student:
        conn.close()
        flash("Online examination not found for this course.")
        return redirect(url_for("student_dashboard"))
        
    questions = conn.execute("SELECT * FROM exam_questions WHERE exam_id=?", (exam["id"],)).fetchall()
    
    if request.method == "POST":
        correct_count = 0
        total_questions = len(questions)
        
        for q in questions:
            user_choice = request.form.get(f"q_{q['id']}", "").upper()
            if user_choice == q["correct_opt"]:
                correct_count += 1
                
        pct = round((correct_count / (total_questions if total_questions > 0 else 1)) * 100, 1)
        grade, _, _ = calculate_grade(pct)
        
        # Record attempt
        conn.execute("""
            INSERT INTO exam_attempts(exam_id, student_id, score, max_score, percentage, completed_at)
            VALUES(?,?,?,?,?,?)
        """, (exam["id"], student["id"], correct_count * 25, total_questions * 25, pct, datetime.now().strftime("%b %d, %Y %I:%M %p")))
        
        # Sync exam score directly into performance table
        conn.execute("""
            UPDATE performance 
            SET exam = ?
            WHERE student_id=? AND course_id=?
        """, (pct, student["id"], course_id))
        
        conn.commit()
        conn.close()
        
        flash(f"🎉 Exam completed! You scored {correct_count}/{total_questions} ({pct}% - Grade {grade}). Your academic record has been updated.")
        return redirect(url_for("student_dashboard"))
        
    # Check if student already attempted
    past_attempt = conn.execute("SELECT * FROM exam_attempts WHERE exam_id=? AND student_id=? ORDER BY id DESC LIMIT 1", (exam["id"], student["id"])).fetchone()
    conn.close()
    
    return render_template("exam.html", course=course, exam=exam, questions=questions, past_attempt=past_attempt)

# ==========================================
# DASHBOARDS
# ==========================================

@app.route("/student")
def student_dashboard():
    if not require_role("student"):
        return redirect(url_for("login"))
    conn = get_db()
    student = conn.execute(
        "SELECT s.*, u.name, u.email FROM students s JOIN users u ON u.id=s.user_id WHERE s.user_id=?", (session["user_id"],)
    ).fetchone()
    if not student:
        conn.close()
        flash("Student profile not found.")
        return redirect(url_for("home"))

    rows = student_data(student["id"])
    analysis = ai_analysis(rows)
    
    # Enrolled courses IDs
    enrolled_course_ids = [r["course_id"] for r in rows]
    
    # Assignments for enrolled courses
    assignments = []
    if enrolled_course_ids:
        placeholders = ",".join("?" * len(enrolled_course_ids))
        assignments = conn.execute(f"""
            SELECT a.*, c.name as course_name, c.code as course_code,
                   sub.status as sub_status, sub.grade as sub_grade, sub.feedback as sub_feedback
            FROM assignments a
            JOIN courses c ON c.id=a.course_id
            LEFT JOIN assignment_submissions sub ON sub.assignment_id=a.id AND sub.student_id=?
            WHERE a.course_id IN ({placeholders})
            ORDER BY a.id DESC
        """, [student["id"]] + enrolled_course_ids).fetchall()
        
    # Online Exams available
    exams = []
    if enrolled_course_ids:
        placeholders = ",".join("?" * len(enrolled_course_ids))
        exams = conn.execute(f"""
            SELECT e.*, c.name as course_name, c.code as course_code,
                   att.percentage as latest_score, att.completed_at
            FROM exams e
            JOIN courses c ON c.id=e.course_id
            LEFT JOIN (
                SELECT exam_id, percentage, completed_at, MAX(id) 
                FROM exam_attempts 
                WHERE student_id=? 
                GROUP BY exam_id
            ) att ON att.exam_id=e.id
            WHERE e.course_id IN ({placeholders})
        """, [student["id"]] + enrolled_course_ids).fetchall()

    conn.close()
    return render_template(
        "student.html", 
        student=student, 
        rows=rows, 
        analysis=analysis,
        assignments=assignments,
        exams=exams
    )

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

    # Recent Submissions for Review
    submissions = conn.execute("""
        SELECT sub.*, u.name as student_name, s.roll_no, a.title as assignment_title, c.code as course_code
        FROM assignment_submissions sub
        JOIN students s ON s.id=sub.student_id
        JOIN users u ON u.id=s.user_id
        JOIN assignments a ON a.id=sub.assignment_id
        JOIN courses c ON c.id=a.course_id
        ORDER BY sub.id DESC LIMIT 10
    """).fetchall()

    conn.close()
    return render_template(
        "teacher.html",
        rows=risk_rows,
        students=students_list,
        courses=courses_list,
        submissions=submissions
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
    
    overall_inst_pct = round(0.25 * avg_att + 0.25 * avg_assign + 0.50 * avg_exam, 1)
    inst_grade, _, inst_grade_class = calculate_grade(overall_inst_pct)

    # Full student management list
    students_list = conn.execute("""
        SELECT s.id as student_id, s.roll_no, s.department, s.year, u.id as user_id, u.name, u.email
        FROM students s
        JOIN users u ON u.id=s.user_id
        ORDER BY s.roll_no
    """).fetchall()

    # Full teacher management list
    teachers_list = conn.execute("""
        SELECT id as user_id, name, email FROM users WHERE role='teacher' ORDER BY name
    """).fetchall()

    courses_list = conn.execute("SELECT * FROM courses ORDER BY name").fetchall()
    
    # Recent contact messages for admin
    messages = conn.execute("SELECT * FROM contact_messages ORDER BY id DESC LIMIT 5").fetchall()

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
        teachers_list=teachers_list,
        courses=courses_list,
        messages=messages
    )

# ==========================================
# ADMIN FULL CRUD ACTIONS
# ==========================================

@app.route("/admin/add_student", methods=["POST"])
def admin_add_student():
    if not require_role("admin"):
        flash("Unauthorized.")
        return redirect(url_for("login"))
        
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "student123").strip()
    roll_no = request.form.get("roll_no", "").strip()
    department = request.form.get("department", "AI & Data Science").strip()
    year = request.form.get("year", "1st Year").strip()
    
    if not name or not email or not roll_no:
        flash("Please fill in student name, email, and roll number.")
        return redirect(url_for("admin_dashboard"))
        
    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if existing:
        conn.close()
        flash("A user with this email already exists.")
        return redirect(url_for("admin_dashboard"))
        
    cursor = conn.cursor()
    cursor.execute("INSERT INTO users(name, email, password, role) VALUES(?,?,?,?)", (name, email, password, "student"))
    user_id = cursor.lastrowid
    cursor.execute("INSERT INTO students(user_id, roll_no, department, year) VALUES(?,?,?,?)", (user_id, roll_no, department, year))
    student_id = cursor.lastrowid
    
    # Auto-enroll in active courses
    courses = conn.execute("SELECT id FROM courses").fetchall()
    for c in courses:
        cursor.execute("INSERT INTO performance(student_id, course_id, attendance, assignment, exam) VALUES(?,?,?,?,?)",
                       (student_id, c["id"], 80.0, 75.0, 70.0))
                       
    conn.commit()
    conn.close()
    flash(f"✓ Student '{name}' ({roll_no}) registered successfully.")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/add_teacher", methods=["POST"])
def admin_add_teacher():
    if not require_role("admin"):
        flash("Unauthorized.")
        return redirect(url_for("login"))
        
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "teacher123").strip()
    
    if not name or not email:
        flash("Please fill in teacher name and email.")
        return redirect(url_for("admin_dashboard"))
        
    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if existing:
        conn.close()
        flash("A user with this email already exists.")
        return redirect(url_for("admin_dashboard"))
        
    conn.execute("INSERT INTO users(name, email, password, role) VALUES(?,?,?,?)", (name, email, password, "teacher"))
    conn.commit()
    conn.close()
    flash(f"✓ Teacher '{name}' added successfully.")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/add_course", methods=["POST"])
def admin_add_course():
    if not require_role("admin"):
        flash("Unauthorized.")
        return redirect(url_for("login"))
        
    name = request.form.get("name", "").strip()
    code = request.form.get("code", "").strip().upper()
    teacher = request.form.get("teacher", "").strip()
    category = request.form.get("category", "Computer Science").strip()
    credits = int(request.form.get("credits", 4))
    schedule = request.form.get("schedule", "Mon/Wed 10:00 AM - 11:30 AM").strip()
    description = request.form.get("description", "").strip()
    syllabus = request.form.get("syllabus", "").strip()
    
    if not name or not code or not teacher:
        flash("Please provide course name, course code, and instructor.")
        return redirect(url_for("admin_dashboard"))
        
    conn = get_db()
    existing = conn.execute("SELECT id FROM courses WHERE code=?", (code,)).fetchone()
    if existing:
        conn.close()
        flash(f"A course with code '{code}' already exists.")
        return redirect(url_for("admin_dashboard"))
        
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO courses(name, code, teacher, category, credits, schedule, description, syllabus, rating)
        VALUES(?,?,?,?,?,?,?,?,?)
    """, (name, code, teacher, category, credits, schedule, description, syllabus, 4.9))
    new_course_id = cursor.lastrowid
    
    # Auto-create mock exam for the new course
    cursor.execute("INSERT INTO exams(course_id, title, duration_mins, total_marks) VALUES(?,?,?,?)",
                   (new_course_id, f"{name} - Assessment Quiz", 15, 100))
    exam_id = cursor.lastrowid
    
    cursor.execute("INSERT INTO exam_questions(exam_id, question, opt_a, opt_b, opt_c, opt_d, correct_opt) VALUES(?,?,?,?,?,?,?)",
                   (exam_id, f"What is the primary objective of studying {name}?", "Theoretical Memorization", "Practical Problem Solving & Application", "Random Guessing", "None of the above", "B"))
    
    conn.commit()
    conn.close()
    flash(f"✓ Course '{name}' ({code}) created successfully with auto-generated assessment quiz.")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete_user/<int:user_id>", methods=["POST"])
def admin_delete_user(user_id):
    if not require_role("admin"):
        flash("Unauthorized.")
        return redirect(url_for("login"))
    if user_id == session.get("user_id"):
        flash("Cannot delete your own admin account.")
        return redirect(url_for("admin_dashboard"))
        
    conn = get_db()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    flash("✓ User account removed.")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete_course/<int:course_id>", methods=["POST"])
def admin_delete_course(course_id):
    if not require_role("admin"):
        flash("Unauthorized.")
        return redirect(url_for("login"))
        
    conn = get_db()
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("DELETE FROM courses WHERE id=?", (course_id,))
    conn.commit()
    conn.close()
    flash("✓ Course deleted successfully.")
    return redirect(url_for("admin_dashboard"))

# ==========================================
# MARKS / PERFORMANCE / CALCULATOR
# ==========================================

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

            max_m = max(1.0, max_m)
            obt = max(0.0, min(obt, max_m))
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
    student = conn.execute("SELECT s.*, u.name FROM students s JOIN users u ON u.id=s.user_id WHERE s.id=?", (student_id,)).fetchone()
    course = conn.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()

    if not student or not course:
        flash("Selected student or course not found.")
        conn.close()
        return redirect(url_for(f"{session['role']}_dashboard"))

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

    calculated_pct = round(0.20 * att + 0.30 * assign + 0.50 * ex, 1)
    grade, _, _ = calculate_grade(calculated_pct)
    flash(f"✓ Recorded assessment for {student['name']} in {course['name']}! Score: {calculated_pct}% (Grade {grade})")

    return redirect(url_for(f"{session['role']}_dashboard"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
