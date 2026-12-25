import hashlib
import hmac
import os
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "college_erp.db")


def hash_password(password, salt=None):
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    if salt is None:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        100_000,
    )
    return f"{salt}${dk.hex()}"


def verify_password(stored_password, plain_password):
    """Verify a password against a stored 'salt$hash' (or legacy plaintext)."""
    if "$" not in stored_password:
        return hmac.compare_digest(stored_password, plain_password)
    salt, _ = stored_password.split("$", 1)
    expected = hash_password(plain_password, salt=salt)
    return hmac.compare_digest(stored_password, expected)


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Admin / User Accounts Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            roll_no TEXT
        )
    """)

    # Migration for existing databases created before roll_no was added
    cols = [r[1] for r in cur.execute("PRAGMA table_info(admins)").fetchall()]
    if "roll_no" not in cols:
        cur.execute("ALTER TABLE admins ADD COLUMN roll_no TEXT")

    # Courses Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            duration TEXT NOT NULL,
            seats INTEGER DEFAULT 60
        )
    """)

    # Students Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            address TEXT,
            photo_path TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Attendance Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL,
            UNIQUE(student_id, date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    # Activity Log Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    # Fees Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            paid_amount REAL DEFAULT 0,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(student_id),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        )
    """)

    # Seed Default Accounts (Admin, Faculty, Student)
    default_users = [
        ("admin", "admin123", "Dr. Rajesh Sharma", "ERP Administrator", None),
        ("faculty", "faculty123", "Prof. Snehal Kulkarni", "Faculty", None),
        ("student", "student123", "Aniruddha Mahalle", "Student", "CE2401"),
    ]
    for username, pwd, full_name, role, roll_no in default_users:
        cur.execute("SELECT COUNT(*) FROM admins WHERE username = ?", (username,))
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO admins (username, password, full_name, role, roll_no) VALUES (?, ?, ?, ?, ?)",
                (username, hash_password(pwd), full_name, role, roll_no)
            )

    # Seed Courses
    cur.execute("SELECT COUNT(*) FROM courses")
    if cur.fetchone()[0] == 0:
        sample_courses = [
            ("CS101", "B.Tech Computer Engineering", "Computer", "4 Years", 120),
            ("IT201", "B.Tech Information Technology", "IT", "4 Years", 60),
            ("EC301", "B.Tech Electronics & Telecom", "E&TC", "4 Years", 60),
            ("ME401", "B.Tech Mechanical Engineering", "Mechanical", "4 Years", 60),
            ("AI501", "B.Tech AI & Data Science", "AI & DS", "4 Years", 60),
        ]
        cur.executemany(
            "INSERT INTO courses (code, name, department, duration, seats) VALUES (?, ?, ?, ?, ?)",
            sample_courses
        )

    # Seed Students
    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        today = datetime.now()
        sample_students = [
            ("CE2401", "Aniruddha Mahalle", "aniruddha@college.edu", "9876543210", "Computer", "Third Year", "Pune, MH", "", (today - timedelta(days=5)).strftime("%Y-%m-%d")),
            ("CE2402", "Priya Deshmukh", "priya.d@college.edu", "9876543211", "Computer", "Third Year", "Mumbai, MH", "", (today - timedelta(days=4)).strftime("%Y-%m-%d")),
            ("IT2401", "Rohan Kulkarni", "rohan.k@college.edu", "9876543212", "IT", "Second Year", "Nashik, MH", "", (today - timedelta(days=3)).strftime("%Y-%m-%d")),
            ("AI2401", "Sneha Patil", "sneha.p@college.edu", "9876543213", "AI & DS", "First Year", "Nagpur, MH", "", (today - timedelta(days=2)).strftime("%Y-%m-%d")),
            ("EC2401", "Aditya Joshi", "aditya.j@college.edu", "9876543214", "E&TC", "Final Year", "Thane, MH", "", (today - timedelta(days=1)).strftime("%Y-%m-%d")),
            ("ME2401", "Meera Nair", "meera.n@college.edu", "9876543215", "Mechanical", "Second Year", "Pune, MH", "", today.strftime("%Y-%m-%d")),
        ]
        cur.executemany(
            """INSERT INTO students (roll_no, name, email, phone, department, year, address, photo_path, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            sample_students
        )

        # Seed Today's Attendance
        today_str = today.strftime("%Y-%m-%d")
        statuses = ["Present", "Present", "Present", "Absent", "Present", "Present"]
        cur.execute("SELECT id FROM students ORDER BY id")
        for idx, row in enumerate(cur.fetchall()):
            cur.execute(
                "INSERT OR IGNORE INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
                (row["id"], today_str, statuses[idx % len(statuses)])
            )

        # Seed Activities
        acts = [
            ("New student Meera Nair registered in Mechanical.", today.strftime("%I:%M %p")),
            ("Attendance marked for today's morning session.", (today - timedelta(hours=1)).strftime("%I:%M %p")),
            ("Course AI501 seat limit updated to 60.", (today - timedelta(hours=3)).strftime("%I:%M %p")),
            ("System backup completed successfully.", (today - timedelta(hours=5)).strftime("%I:%M %p")),
        ]
        cur.executemany("INSERT INTO activities (message, timestamp) VALUES (?, ?)", acts)

    # Seed Sample Fees if empty and students exist
    cur.execute("SELECT COUNT(*) FROM fees")
    if cur.fetchone()[0] == 0:
        today_str = datetime.now().strftime("%Y-%m-%d")
        due_str = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        fee_samples = [
            (85000.0, 85000.0, "Paid"),
            (85000.0, 50000.0, "Partial"),
            (75000.0, 75000.0, "Paid"),
            (90000.0, 0.0, "Pending"),
            (80000.0, 40000.0, "Partial"),
            (75000.0, 0.0, "Pending"),
        ]
        cur.execute("SELECT id FROM students ORDER BY id")
        for idx, row in enumerate(cur.fetchall()):
            total, paid, status = fee_samples[idx % len(fee_samples)]
            cur.execute(
                """INSERT OR IGNORE INTO fees (student_id, total_amount, paid_amount, due_date, status, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (row["id"], total, paid, due_str, status, today_str)
            )

    conn.commit()
    conn.close()

def log_activity(message):
    conn = get_connection()
    conn.execute(
        "INSERT INTO activities (message, timestamp) VALUES (?, ?)",
        (message, datetime.now().strftime("%I:%M %p"))
    )
    conn.commit()
    conn.close()

def verify_login(username, password):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM admins WHERE username = ?",
        (username,)
    ).fetchone()
    if row and verify_password(row["password"], password):
        if "$" not in row["password"]:
            # Upgrade legacy plaintext password to hashed format on login
            conn.execute(
                "UPDATE admins SET password = ? WHERE id = ?",
                (hash_password(password), row["id"])
            )
            conn.commit()
        admin_data = dict(row)
        conn.close()
        return admin_data
    conn.close()
    return None

def update_admin_profile(username, full_name, new_password=None):
    conn = get_connection()
    if new_password:
        conn.execute(
            "UPDATE admins SET full_name = ?, password = ? WHERE username = ?",
            (full_name, hash_password(new_password), username)
        )
    else:
        conn.execute(
            "UPDATE admins SET full_name = ? WHERE username = ?",
            (full_name, username)
        )
    conn.commit()
    conn.close()
    log_activity("Admin profile settings updated.")

def get_dashboard_stats():
    conn = get_connection()
    today_str = datetime.now().strftime("%Y-%m-%d")
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    present_today = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Present'", (today_str,)
    ).fetchone()[0]
    absent_today = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE date = ? AND status = 'Absent'", (today_str,)
    ).fetchone()[0]
    conn.close()
    return total_students, total_courses, present_today, absent_today

def get_enrollment_by_dept():
    conn = get_connection()
    rows = conn.execute(
        "SELECT department, COUNT(*) as count FROM students GROUP BY department"
    ).fetchall()
    conn.close()
    return [(r["department"], r["count"]) for r in rows]

def get_students(search="", department="All"):
    conn = get_connection()
    query = "SELECT * FROM students WHERE 1=1"
    params = []
    if search:
        query += " AND (name LIKE ? OR roll_no LIKE ? OR email LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like])
    if department and department != "All":
        query += " AND department = ?"
        params.append(department)
    query += " ORDER BY id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_student(roll_no, name, email, phone, department, year, address, photo_path=""):
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO students (roll_no, name, email, phone, department, year, address, photo_path, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (roll_no, name, email, phone, department, year, address, photo_path, datetime.now().strftime("%Y-%m-%d"))
        )
        conn.commit()
        log_activity(f"Added student {name} ({roll_no}).")
        return True, "Student registered successfully!"
    except sqlite3.IntegrityError:
        return False, "Roll Number already exists. Please use a unique Roll Number."
    finally:
        conn.close()

def update_student(student_id, roll_no, name, email, phone, department, year, address, photo_path):
    conn = get_connection()
    try:
        conn.execute(
            """UPDATE students
               SET roll_no=?, name=?, email=?, phone=?, department=?, year=?, address=?, photo_path=?
               WHERE id=?""",
            (roll_no, name, email, phone, department, year, address, photo_path, student_id)
        )
        conn.commit()
        log_activity(f"Updated profile for {name} ({roll_no}).")
        return True, "Student updated successfully!"
    except sqlite3.IntegrityError:
        return False, "Roll Number already belongs to another student."
    finally:
        conn.close()

def delete_student(student_id, name):
    conn = get_connection()
    conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()
    log_activity(f"Deleted student record: {name}.")

def get_attendance_for_date(date_str):
    conn = get_connection()
    rows = conn.execute("""
        SELECT s.id, s.roll_no, s.name, s.department, s.year,
               COALESCE(a.status, 'Not Marked') as status
        FROM students s
        LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ?
        ORDER BY s.roll_no ASC
    """, (date_str,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def mark_attendance(student_id, date_str, status):
    conn = get_connection()
    conn.execute("""
        INSERT INTO attendance (student_id, date, status)
        VALUES (?, ?, ?)
        ON CONFLICT(student_id, date) DO UPDATE SET status = excluded.status
    """, (student_id, date_str, status))
    conn.commit()
    conn.close()

def get_courses():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_departments():
    """Return sorted unique department names from the courses table."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT DISTINCT department FROM courses ORDER BY department ASC"
    ).fetchall()
    conn.close()
    depts = [r["department"] for r in rows if r["department"]]
    return depts if depts else ["Computer", "IT", "AI & DS", "E&TC", "Mechanical"]

def get_student_attendance_summary(student_id):
    """Return (present_count, total_count, percentage) for a student."""
    conn = get_connection()
    total = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ?", (student_id,)
    ).fetchone()[0]
    present = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Present'",
        (student_id,)
    ).fetchone()[0]
    conn.close()
    pct = round((present / total) * 100, 1) if total > 0 else 0.0
    return present, total, pct

def get_attendance_report(date_str=None):
    """Return attendance rows joined with student info for CSV export."""
    conn = get_connection()
    if date_str:
        rows = conn.execute("""
            SELECT a.date, s.roll_no, s.name, s.department, s.year, a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE a.date = ?
            ORDER BY s.roll_no ASC
        """, (date_str,)).fetchall()
    else:
        rows = conn.execute("""
            SELECT a.date, s.roll_no, s.name, s.department, s.year, a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            ORDER BY a.date DESC, s.roll_no ASC
        """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_course(code, name, department, duration, seats):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO courses (code, name, department, duration, seats) VALUES (?, ?, ?, ?, ?)",
            (code, name, department, duration, int(seats))
        )
        conn.commit()
        log_activity(f"Added new course: {code} - {name}.")
        return True, "Course added successfully!"
    except sqlite3.IntegrityError:
        return False, "Course code already exists."
    finally:
        conn.close()

def delete_course(course_id, code):
    conn = get_connection()
    conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    conn.commit()
    conn.close()
    log_activity(f"Deleted course: {code}.")

def get_recent_activities(limit=6):
    conn = get_connection()
    rows = conn.execute(
        "SELECT message, timestamp FROM activities ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_student_by_roll(roll_no):
    if not roll_no:
        return None
    conn = get_connection()
    row = conn.execute("SELECT * FROM students WHERE roll_no = ?", (roll_no,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_student_attendance_history(student_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT date, status FROM attendance WHERE student_id = ? ORDER BY date DESC",
        (student_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _compute_fee_status(total_amount, paid_amount):
    if total_amount > 0 and paid_amount >= total_amount:
        return "Paid"
    if paid_amount > 0:
        return "Partial"
    return "Pending"


def get_fees(student_id=None, status="All"):
    conn = get_connection()
    query = """
        SELECT f.id, f.student_id, s.roll_no, s.name, s.department, s.year,
               f.total_amount, f.paid_amount,
               (f.total_amount - f.paid_amount) AS pending_amount,
               f.due_date, f.status, f.updated_at
        FROM fees f
        JOIN students s ON f.student_id = s.id
        WHERE 1=1
    """
    params = []
    if student_id is not None:
        query += " AND f.student_id = ?"
        params.append(student_id)
    if status and status != "All":
        query += " AND f.status = ?"
        params.append(status)
    query += " ORDER BY f.status DESC, s.roll_no ASC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_fee_summary(student_id=None):
    conn = get_connection()
    if student_id is not None:
        row = conn.execute("""
            SELECT COALESCE(SUM(total_amount), 0),
                   COALESCE(SUM(paid_amount), 0),
                   COALESCE(SUM(total_amount - paid_amount), 0),
                   COALESCE(SUM(CASE WHEN status != 'Paid' THEN 1 ELSE 0 END), 0)
            FROM fees WHERE student_id = ?
        """, (student_id,)).fetchone()
    else:
        row = conn.execute("""
            SELECT COALESCE(SUM(total_amount), 0),
                   COALESCE(SUM(paid_amount), 0),
                   COALESCE(SUM(total_amount - paid_amount), 0),
                   COALESCE(SUM(CASE WHEN status != 'Paid' THEN 1 ELSE 0 END), 0)
            FROM fees
        """).fetchone()
    conn.close()
    return float(row[0]), float(row[1]), float(row[2]), int(row[3])


def save_fee_record(student_id, total_amount, paid_amount, due_date):
    total_amount = float(total_amount)
    paid_amount = max(0.0, min(float(paid_amount), total_amount))
    status = _compute_fee_status(total_amount, paid_amount)
    today_str = datetime.now().strftime("%Y-%m-%d")
    conn = get_connection()
    conn.execute("""
        INSERT INTO fees (student_id, total_amount, paid_amount, due_date, status, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            total_amount = excluded.total_amount,
            paid_amount = excluded.paid_amount,
            due_date = excluded.due_date,
            status = excluded.status,
            updated_at = excluded.updated_at
    """, (student_id, total_amount, paid_amount, due_date, status, today_str))
    conn.commit()
    conn.close()
    log_activity(f"Updated fee record (₹{paid_amount:,.0f} / ₹{total_amount:,.0f}, {status}).")
    return True, "Fee record saved successfully!"


def record_fee_payment(fee_id, amount):
    amount = float(amount)
    if amount <= 0:
        return False, "Payment amount must be greater than zero."
    conn = get_connection()
    row = conn.execute(
        "SELECT student_id, total_amount, paid_amount FROM fees WHERE id = ?", (fee_id,)
    ).fetchone()
    if not row:
        conn.close()
        return False, "Fee record not found."
    new_paid = min(float(row["total_amount"]), float(row["paid_amount"]) + amount)
    status = _compute_fee_status(float(row["total_amount"]), new_paid)
    today_str = datetime.now().strftime("%Y-%m-%d")
    conn.execute(
        "UPDATE fees SET paid_amount = ?, status = ?, updated_at = ? WHERE id = ?",
        (new_paid, status, today_str, fee_id)
    )
    conn.commit()
    conn.close()
    log_activity(f"Recorded fee payment of ₹{amount:,.0f} ({status}).")
    return True, f"Payment recorded! Status is now {status}."


def delete_fee_record(fee_id, student_name):
    conn = get_connection()
    conn.execute("DELETE FROM fees WHERE id = ?", (fee_id,))
    conn.commit()
    conn.close()
    log_activity(f"Deleted fee record for {student_name}.")