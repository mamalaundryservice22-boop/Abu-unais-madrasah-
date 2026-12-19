import sqlite3
import secrets
import os
from flask import Flask, request, redirect, session, render_template_string
from werkzeug.security import check_password_hash, generate_password_hash
if __name__ == "__main__":
    @app.route("/portal")
@app.route("/portal.html")
def portal_page():
    return render_template_string(
        open("portal.html", encoding="utf-8").read()
    )
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

def database():
    db = sqlite3.connect(os.environ.get("DATABASE_PATH", "abu_unais.db"))
    db.row_factory = sqlite3.Row
    return db

STYLE = """
<style>
body{font-family:Arial;background:#edf5ef;margin:0;color:#26352c}
header{background:#075b35;color:white;padding:22px;text-align:center}
main{max-width:850px;margin:30px auto;padding:15px}
.card{background:white;padding:25px;margin:15px 0;border-radius:10px;
box-shadow:0 2px 10px #0001}
h2{color:#075b35}
input{width:100%;padding:12px;margin:8px 0;box-sizing:border-box;
border:1px solid #ccc;border-radius:5px}
button,.btn{background:#075b35;color:white;padding:12px 20px;
border:0;border-radius:5px;text-decoration:none;display:inline-block}
table{width:100%;border-collapse:collapse}
td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}
.success{color:green}
.error{color:red}
</style>
"""

LOGIN = """
<!DOCTYPE html><html><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Administrator Login</title>""" + STYLE + """
</head><body>
<header><h2>ABU UNAIS MADRASAH</h2>
<p>Administrator Portal</p></header>
<main><div class="card">
<h2>Administrator Login</h2>
{% if error %}<p class="error">{{ error }}</p>{% endif %}
<form method="POST">
<input name="username" placeholder="Username" required>
<input name="password" type="password" placeholder="Password" required>
<button>Login</button>
</form></div></main></body></html>
"""

def admin_required():
    return session.get("role") == "admin"

@app.route("/")
def home():
    return render_template_string(open("index.html", encoding="utf-8").read())

@app.route("/admin-login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        db = database()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND role='admin'",
            (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["name"] = user["full_name"]
            session["role"] = "admin"
            return redirect("/dashboard")

        return render_template_string(LOGIN, error="Incorrect login details.")

    return render_template_string(LOGIN, error=None)

@app.route("/dashboard")
def dashboard():
    if not admin_required():
        return redirect("/admin-login")
    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Admin Dashboard</title>""" + STYLE + """
    </head><body>
    <header><h1>ABU UNAIS MADRASAH</h1>
    <p>Administrator Dashboard</p></header>
    <main>
    <div class="card"><h2>Welcome, {{ name }}!</h2>
    <p>You have successfully logged in.</p></div>
    <div class="card"><h2>Student Management</h2>
    <p>Register and view students.</p>
    <a class="btn" href="/students">Manage Students</a></div>
    <div class="card"><h2>Teacher Management</h2>
    <p>Register and view teachers.</p>
    <a class="btn" href="/teachers">Manage Teachers</a></div>
    <div class="card"><h2>Admissions</h2>
    <p>View submitted applications.</p>
    <a class="btn" href="/applications">Manage Applications</a></div>
    <div class="card"><h2>Results and Attendance</h2>
    <p>Academic records will be added next.</p></div>
    <div class="card"><h2>Qur'an Progress</h2>
    <p>Memorisation and revision records will be added next.</p></div>
    <a class="btn" href="/logout">Logout</a>
    </main></body></html>
    """, name=session["name"])

@app.route("/students")
def students():
    if not admin_required():
        return redirect("/admin-login")
    db = database()
    records = db.execute("""
        SELECT students.admission_number, users.full_name,
               students.class_level, users.username
        FROM students
        JOIN users ON students.user_id = users.id
        ORDER BY students.id DESC
    """).fetchall()
    db.close()

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Student Management</title>""" + STYLE + """
    </head><body>
    <header><h2>Student Management</h2></header>
    <main>
    <div class="card">
    <h2>Registered Students</h2>
    {% if records %}
    <table><tr><th>Admission No.</th><th>Name</th><th>Class</th></tr>
    {% for student in records %}
    <tr><td>{{ student.admission_number }}</td>
    <td>{{ student.full_name }}</td>
    <td>{{ student.class_level or '-' }}</td></tr>
    {% endfor %}</table>
    {% else %}
    <p>No students registered yet.</p>
    {% endif %}
    </div>
    <div class="card">
    <a class="btn" href="/students/add">Register New Student</a>
    <a class="btn" href="/dashboard">Dashboard</a>
    </div>
    </main></body></html>
    """, records=records)

@app.route("/students/add", methods=["GET", "POST"])
def add_student():
    if not admin_required():
        return redirect("/admin-login")

    message = ""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        admission = request.form.get("admission", "").strip()
        level = request.form.get("level", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if not all([name, admission, level, username, password]):
            message = "Please complete every field."
        elif len(password) < 8:
            message = "Password must be at least 8 characters."
        else:
            db = database()
            try:
                db.execute("BEGIN")
                cursor = db.execute("""
                    INSERT INTO users
                    (full_name, username, password_hash, role)
                    VALUES (?, ?, ?, 'student')
                """, (name, username, generate_password_hash(password)))

                db.execute("""
                    INSERT INTO students
                    (user_id, admission_number, class_level)
                    VALUES (?, ?, ?)
                """, (cursor.lastrowid, admission, level))

                db.commit()
                db.close()
                return redirect("/students")
            except sqlite3.IntegrityError:
                db.rollback()
                db.close()
                message = "Username or admission number already exists."

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Register Student</title>""" + STYLE + """
    </head><body>
    <header><h2>Register New Student</h2></header>
    <main><div class="card">
    {% if message %}<p class="error">{{ message }}</p>{% endif %}
    <form method="POST">
    <input name="name" placeholder="Student full name" required>
    <input name="admission" placeholder="Admission number" required>
    <input name="level" placeholder="Class or level" required>
    <input name="username" placeholder="Student username" required>
    <input name="password" type="password"
    placeholder="Temporary password (minimum 8 characters)" required>
    <button type="submit">Register Student</button>
    </form>
    <p><a href="/students">Back to Students</a></p>
    </div></main></body></html>
    """, message=message)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/admin-login")



@app.route("/student-login", methods=["GET", "POST"])
def student_login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        db = database()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND role='student'",
            (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["role"] = "student"
            return redirect("/student-dashboard")

        error = "Incorrect student username or password."

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Student Login</title>""" + STYLE + """
    </head><body>
    <header><h2>ABU UNAIS MADRASAH</h2>
    <p>Student Portal</p></header>
    <main><div class="card">
    <h2>Student Login</h2>
    {% if error %}<p class="error">{{ error }}</p>{% endif %}
    <form method="POST">
    <input name="username" placeholder="Student username" required>
    <input name="password" type="password"
    placeholder="Password" required>
    <button type="submit">Login</button>
    </form>
    </div></main></body></html>
    """, error=error)


@app.route("/student-dashboard")
def student_dashboard():
    if session.get("role") != "student":
        return redirect("/student-login")

    db = database()

    student = db.execute("""
        SELECT users.full_name, users.username,
               students.admission_number, students.class_level
        FROM users
        JOIN students ON students.user_id = users.id
        WHERE users.id = ?
    """, (session["user_id"],)).fetchone()

    results = db.execute("""
        SELECT subject, score, term
        FROM results WHERE student_id = (
            SELECT id FROM students WHERE user_id = ?
        )
    """, (session["user_id"],)).fetchall()

    progress = db.execute("""
        SELECT surah, from_ayah, to_ayah, teacher_comment
        FROM quran_progress WHERE student_id = (
            SELECT id FROM students WHERE user_id = ?
        )
    """, (session["user_id"],)).fetchall()

    db.close()

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Student Dashboard</title>""" + STYLE + """
    </head><body>
    <header><h1>ABU UNAIS MADRASAH</h1>
    <p>Student Dashboard</p></header>
    <main>
    <div class="card">
    <h2>Welcome, {{ student.full_name }}!</h2>
    <p><b>Admission Number:</b> {{ student.admission_number }}</p>
    <p><b>Username:</b> {{ student.username }}</p>
    <p><b>Class:</b> {{ student.class_level }}</p>
    </div>

    <div class="card">
    <h2>Examination Results</h2>
    {% if results %}
    {% for result in results %}
    <p>{{ result.subject }}: {{ result.score }} ({{ result.term or 'Term not set' }})</p>
    {% endfor %}
    {% else %}
    <p>No results have been published yet.</p>
    {% endif %}
    </div>

    <div class="card">
    <h2>Qur'an Memorisation Progress</h2>
    {% if progress %}
    {% for item in progress %}
    <p><b>{{ item.surah }}</b>:
    Ayahs {{ item.from_ayah }} to {{ item.to_ayah }}</p>
    <p>{{ item.teacher_comment or '' }}</p>
    {% endfor %}
    {% else %}
    <p>No Qur'an progress records have been added yet.</p>
    {% endif %}
    </div>

    <a class="btn" href="/logout">Logout</a>
    </main></body></html>
    """, student=student, results=results, progress=progress)




@app.route("/teachers")
def teachers():
    if not admin_required():
        return redirect("/admin-login")

    db = database()
    records = db.execute("""
        SELECT users.full_name, users.username,
               teachers.staff_number
        FROM teachers
        JOIN users ON users.id = teachers.user_id
        ORDER BY teachers.id DESC
    """).fetchall()
    db.close()

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Teacher Management</title>""" + STYLE + """
    </head><body>
    <header><h2>Teacher Management</h2></header>
    <main>
    <div class="card">
    <h2>Registered Teachers</h2>
    {% if records %}
    <table>
    <tr><th>Name</th><th>Staff Number</th><th>Username</th></tr>
    {% for teacher in records %}
    <tr>
    <td>{{ teacher.full_name }}</td>
    <td>{{ teacher.staff_number }}</td>
    <td>{{ teacher.username }}</td>
    </tr>
    {% endfor %}
    </table>
    {% else %}
    <p>No teachers registered yet.</p>
    {% endif %}
    </div>
    <div class="card">
    <a class="btn" href="/teachers/add">Register New Teacher</a>
    <a class="btn" href="/dashboard">Dashboard</a>
    </div>
    </main></body></html>
    """, records=records)


@app.route("/teachers/add", methods=["GET", "POST"])
def add_teacher():
    if not admin_required():
        return redirect("/admin-login")

    message = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        staff = request.form.get("staff", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if not all([name, staff, username, password]):
            message = "Please complete every field."
        elif len(password) < 8:
            message = "Password must be at least 8 characters."
        else:
            db = database()
            try:
                db.execute("BEGIN")
                cursor = db.execute("""
                    INSERT INTO users
                    (full_name, username, password_hash, role)
                    VALUES (?, ?, ?, 'teacher')
                """, (name, username, generate_password_hash(password)))

                db.execute("""
                    INSERT INTO teachers (user_id, staff_number)
                    VALUES (?, ?)
                """, (cursor.lastrowid, staff))

                db.commit()
                db.close()
                return redirect("/teachers")
            except sqlite3.IntegrityError:
                db.rollback()
                db.close()
                message = "Username or staff number already exists."

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Register Teacher</title>""" + STYLE + """
    </head><body>
    <header><h2>Register New Teacher</h2></header>
    <main><div class="card">
    {% if message %}<p class="error">{{ message }}</p>{% endif %}
    <form method="POST">
    <input name="name" placeholder="Teacher full name" required>
    <input name="staff" placeholder="Staff number" required>
    <input name="username" placeholder="Teacher username" required>
    <input name="password" type="password"
    placeholder="Temporary password (minimum 8 characters)" required>
    <button type="submit">Register Teacher</button>
    </form>
    <p><a href="/teachers">Back to Teachers</a></p>
    </div></main></body></html>
    """, message=message)


@app.route("/teacher-login", methods=["GET", "POST"])
def teacher_login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        db = database()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND role='teacher'",
            (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["role"] = "teacher"
            return redirect("/teacher-dashboard")

        error = "Incorrect teacher username or password."

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Teacher Login</title>""" + STYLE + """
    </head><body>
    <header><h2>ABU UNAIS MADRASAH</h2>
    <p>Teacher Portal</p></header>
    <main><div class="card">
    <h2>Teacher Login</h2>
    {% if error %}<p class="error">{{ error }}</p>{% endif %}
    <form method="POST">
    <input name="username" placeholder="Teacher username" required>
    <input name="password" type="password" placeholder="Password" required>
    <button type="submit">Login</button>
    </form>
    </div></main></body></html>
    """, error=error)


@app.route("/teacher-dashboard")
def teacher_dashboard():
    if session.get("role") != "teacher":
        return redirect("/teacher-login")

    db = database()
    teacher = db.execute("""
        SELECT users.full_name, teachers.staff_number
        FROM users
        JOIN teachers ON teachers.user_id = users.id
        WHERE users.id = ?
    """, (session["user_id"],)).fetchone()
    db.close()

    if not teacher:
        session.clear()
        return redirect("/teacher-login")

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Teacher Dashboard</title>""" + STYLE + """
    </head><body>
    <header><h1>ABU UNAIS MADRASAH</h1>
    <p>Teacher Dashboard</p></header>
    <main>
    <div class="card">
    <h2>Welcome, {{ teacher.full_name }}!</h2>
    <p><b>Staff Number:</b> {{ teacher.staff_number }}</p>
    </div>
    <div class="card">
    <h2>Teacher Account</h2>
    <p>Your teacher account is active.</p>
    <p><a class="btn" href="/teacher-attendance">Manage Student Attendance</a></p>
    <p><a class="btn" href="/teacher-results">Manage Examination Results</a></p>
    <p><a class="btn" href="/teacher-quran">Manage Quran Memorisation & Revision</a></p>
    </div>
    <a class="btn" href="/logout">Logout</a>
    </main></body></html>
    """, teacher=teacher)






@app.route("/teacher-attendance", methods=["GET", "POST"])
def teacher_attendance():
    if session.get("role") != "teacher":
        return redirect("/teacher-login")

    db = database()
    message = ""

    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        status = request.form.get("status")
        attendance_date = request.form.get("attendance_date")

        if not student_id or status not in ["present", "absent", "late"] or not attendance_date:
            message = "Please enter valid attendance details."
        else:
            student = db.execute(
                "SELECT id FROM students WHERE id = ?",
                (student_id,)
            ).fetchone()

            if student:
                existing = db.execute(
                    "SELECT id FROM attendance WHERE student_id = ? AND attendance_date = ?",
                    (student_id, attendance_date)
                ).fetchone()

                if existing:
                    db.execute(
                        "UPDATE attendance SET status = ? WHERE id = ?",
                        (status, existing["id"])
                    )
                else:
                    db.execute(
                        "INSERT INTO attendance (student_id, attendance_date, status) VALUES (?, ?, ?)",
                        (student_id, attendance_date, status)
                    )

                db.commit()
                message = "Attendance saved successfully!"
            else:
                message = "Student not found."

    students = db.execute("""
        SELECT students.id, users.full_name,
        students.admission_number, students.class_level
        FROM students
        JOIN users ON users.id = students.user_id
        ORDER BY users.full_name
    """).fetchall()

    db.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Teacher Attendance</title>
    """ + STYLE + """
    </head><body>
    <header><h2>ABU UNAIS MADRASAH</h2>
    <p>Student Attendance</p></header>
    <main><div class="card">
    <h2>Record Attendance</h2>
    {% if message %}<p>{{ message }}</p>{% endif %}
    {% for student in students %}
    <form method="POST" class="card">
    <h3>{{ student.full_name }}</h3>
    <p>Admission No: {{ student.admission_number }}</p>
    <p>Class: {{ student.class_level }}</p>
    <input type="hidden" name="student_id" value="{{ student.id }}">
    <input type="date" name="attendance_date" required>
    <select name="status">
    <option value="present">Present</option>
    <option value="absent">Absent</option>
    <option value="late">Late</option>
    </select>
    <button type="submit">Save Attendance</button>
    </form>
    {% else %}
    <p>No registered students found.</p>
    {% endfor %}
    <a class="btn" href="/teacher-dashboard">Back to Dashboard</a>
    </div></main></body></html>
    """, students=students, message=message)




@app.route("/teacher-results", methods=["GET", "POST"])
def teacher_results():
    if session.get("role") != "teacher":
        return redirect("/teacher-login")

    db = database()
    message = ""

    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        subject = request.form.get("subject", "").strip()
        score = request.form.get("score", type=float)
        term = request.form.get("term", "").strip()

        if (not student_id or not subject or score is None
                or not 0 <= score <= 100
                or term not in ["First Term", "Second Term", "Third Term"]):
            message = "Please enter valid result details."
        else:
            student = db.execute(
                "SELECT id FROM students WHERE id = ?",
                (student_id,)
            ).fetchone()

            if student:
                db.execute("""
                    INSERT INTO results (student_id, subject, score, term)
                    VALUES (?, ?, ?, ?)
                """, (student_id, subject, score, term))
                db.commit()
                message = "Student result saved successfully!"
            else:
                message = "Student not found."

    students = db.execute("""
        SELECT students.id, users.full_name,
        students.admission_number
        FROM students
        JOIN users ON users.id = students.user_id
        ORDER BY users.full_name
    """).fetchall()

    db.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Teacher Results</title>
    """ + STYLE + """
    </head><body>
    <header><h2>ABU UNAIS MADRASAH</h2>
    <p>Examination Results</p></header>
    <main><div class="card">
    <h2>Record Student Results</h2>
    {% if message %}<p>{{ message }}</p>{% endif %}
    {% if students %}
    <form method="POST">
    <label>Student</label>
    <select name="student_id" required>
    {% for student in students %}
    <option value="{{ student.id }}">
    {{ student.full_name }} - {{ student.admission_number }}
    </option>
    {% endfor %}
    </select>

    <label>Subject</label>
    <input name="subject" placeholder="Enter subject" required>

    <label>Score (0-100)</label>
    <input type="number" name="score" min="0" max="100"
    step="0.01" required>

    <label>Academic Term</label>
    <select name="term" required>
    <option>First Term</option>
    <option>Second Term</option>
    <option>Third Term</option>
    </select>

    <button type="submit">Save Result</button>
    </form>
    {% else %}
    <p>No registered students found.</p>
    {% endif %}
    <a class="btn" href="/teacher-dashboard">Back to Dashboard</a>
    </div></main></body></html>
    """, students=students, message=message)




@app.route("/teacher-quran", methods=["GET", "POST"])
def teacher_quran():
    if session.get("role") != "teacher":
        return redirect("/teacher-login")

    db = database()
    message = ""

    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        surah = request.form.get("surah", "").strip()
        from_ayah = request.form.get("from_ayah", type=int)
        to_ayah = request.form.get("to_ayah", type=int)
        revision_notes = request.form.get("revision_notes", "").strip()
        teacher_comment = request.form.get("teacher_comment", "").strip()

        if (not student_id or not surah or not from_ayah
                or not to_ayah or from_ayah < 1
                or to_ayah < from_ayah):
            message = "Please enter valid student, Surah and Ayah details."
        else:
            student = db.execute(
                "SELECT id FROM students WHERE id = ?",
                (student_id,)
            ).fetchone()

            if student:
                db.execute("""
                    INSERT INTO quran_progress
                    (student_id, surah, from_ayah, to_ayah,
                     revision_notes, teacher_comment)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    student_id, surah, from_ayah, to_ayah,
                    revision_notes, teacher_comment
                ))
                db.commit()
                message = "Quran progress saved successfully!"
            else:
                message = "Student not found."

    students = db.execute("""
        SELECT students.id, users.full_name,
        students.admission_number
        FROM students
        JOIN users ON users.id = students.user_id
        ORDER BY users.full_name
    """).fetchall()

    db.close()

    return render_template_string("""
    <!DOCTYPE html>
    <html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Quran Memorisation</title>
    """ + STYLE + """
    </head><body>
    <header>
    <h2>ABU UNAIS MADRASAH</h2>
    <p>Quran Memorisation and Revision</p>
    </header>
    <main><div class="card">
    <h2>Record Student Quran Progress</h2>
    {% if message %}<p>{{ message }}</p>{% endif %}

    {% if students %}
    <form method="POST">
    <label>Select Student</label>
    <select name="student_id" required>
    {% for student in students %}
    <option value="{{ student.id }}">
    {{ student.full_name }} - {{ student.admission_number }}
    </option>
    {% endfor %}
    </select>

    <label>Surah Name</label>
    <input name="surah" placeholder="e.g. Al-Baqarah" required>

    <label>Starting Ayah</label>
    <input type="number" name="from_ayah" min="1" required>

    <label>Ending Ayah</label>
    <input type="number" name="to_ayah" min="1" required>

    <label>Revision Notes</label>
    <textarea name="revision_notes"
    placeholder="Enter revision notes"></textarea>

    <label>Teacher's Comments</label>
    <textarea name="teacher_comment"
    placeholder="Enter teacher comments"></textarea>

    <button type="submit">Save Quran Progress</button>
    </form>
    {% else %}
    <p>No registered students found.</p>
    {% endif %}

    <a class="btn" href="/teacher-dashboard">Back to Dashboard</a>
    </div></main></body></html>
    """ , students=students, message=message)

@app.route("/apply", methods=["GET", "POST"])
def apply():
    message = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        programme = request.form.get("programme", "").strip()

        if not all([name, phone, programme]):
            message = "Please complete all fields."
        else:
            db = database()
            db.execute("""
                INSERT INTO admissions
                (applicant_name, phone, programme)
                VALUES (?, ?, ?)
            """, (name, phone, programme))
            db.commit()
            db.close()
            message = "Your application has been submitted successfully!"

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Admission Application</title>""" + STYLE + """
    </head><body>
    <header><h2>ABU UNAIS MADRASAH</h2>
    <p>Online Admission Application</p></header>
    <main><div class="card">
    <h2>Apply for Admission</h2>
    <p>{{ message }}</p>
    <form method="POST">
    <input name="name" placeholder="Applicant full name" required>
    <input name="phone" placeholder="Phone number" required>
    <input name="programme" placeholder="Programme of interest" required>
    <button type="submit">Submit Application</button>
    </form>
    </div></main></body></html>
    """, message=message)


@app.route("/applications")
def applications():
    if not admin_required():
        return redirect("/admin-login")

    db = database()
    records = db.execute("""
        SELECT * FROM admissions ORDER BY id DESC
    """).fetchall()
    db.close()

    return render_template_string("""
    <!DOCTYPE html><html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Admission Applications</title>""" + STYLE + """
    </head><body>
    <header><h2>Admission Applications</h2></header>
    <main><div class="card">
    {% if records %}
    <table>
    <tr><th>Name</th><th>Phone</th><th>Programme</th><th>Status</th></tr>
    {% for item in records %}
    <tr>
    <td>{{ item.applicant_name }}</td>
    <td>{{ item.phone }}</td>
    <td>{{ item.programme }}</td>
    <td>
{{ item.status }}
</td>
<td>
<form method="POST" action="/application-status">
<input type="hidden" name="application_id" value="{{ item.id }}">
<select name="status">
<option value="pending" {% if item.status == 'pending' %}selected{% endif %}>Pending</option>
<option value="approved" {% if item.status == 'approved' %}selected{% endif %}>Approved</option>
<option value="rejected" {% if item.status == 'rejected' %}selected{% endif %}>Rejected</option>
</select>
<button type="submit">Update</button>
</form>
</td>
    </tr>
    {% endfor %}
    </table>
    {% else %}
    <p>No applications received yet.</p>
    {% endif %}
    </div>
    <a class="btn" href="/dashboard">Back to Dashboard</a>
    </main></body></html>
    """, records=records)



@app.route("/application-status", methods=["GET", "POST"])
def application_status():
    if session.get("role") != "admin":
        return redirect("/admin-login")

    message = ""

    if request.method == "POST":
        application_id = request.form.get("application_id")
        status = request.form.get("status")

        if status not in ["pending", "approved", "rejected"]:
            message = "Invalid application status."
        else:
            db = database()
            db.execute(
                "UPDATE admissions SET status = ? WHERE id = ?",
                (status, application_id)
            )
            db.commit()
            db.close()
            message = "Application status updated successfully."

    return """
    <h2>Update Application Status</h2>
    <p>Enter the application ID shown on the applications page.</p>
    <form method="POST">
        <input type="number" name="application_id"
        placeholder="Application ID" required>
        <br><br>
        <select name="status">
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
        </select>
        <br><br>
        <button type="submit">Update Status</button>
    </form>
    <p>{{ message }}</p>
    <a href="/applications">Back to Applications</a>
    """


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
