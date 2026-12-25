# Apex College ERP — Project Guide

A simple, beginner-friendly guide to help you understand how this project works, what is already built, and what we are improving step by step.

---

## 1. What This Project Is

**Apex College ERP** is a desktop **Student Management System** built in Python. An admin can log in to manage students, courses, daily attendance, reports, and their own profile. All data is stored locally on your computer inside a single SQLite database file (`college_erp.db`).

### Tech Stack
- **Python** — main programming language
- **CustomTkinter** — builds the modern desktop UI (windows, sidebar, buttons, forms)
- **SQLite (`sqlite3`)** — built-in database (no separate server needed)
- **Pillow (`PIL`)** — loads and crops student photos into circular avatars
- **Matplotlib** — draws the dashboard bar chart and attendance donut chart

---

## 2. How the Project Works (Big Picture)

Think of the app in 3 simple parts:

```text
User clicks a button in main.py (UI)
        │
        ▼
main.py calls a helper function in database.py (Logic / DB layer)
        │
        ▼
database.py runs SQL on college_erp.db (Data) and returns results
```

### Files in This Folder
| File | What It Does |
| :--- | :--- |
| `main.py` | The desktop app UI: login window, sidebar navigation, dashboard, students, attendance, courses, reports, and settings. |
| `database.py` | Creates the database tables, adds sample data on first run, hashes passwords, and handles all reading/writing to SQLite. |
| `requirements.txt` | Lists the external Python packages needed to run the app. |
| `college_erp.db` | Created automatically the first time you run the app (stores all records). |
| `student_photos/` | Created automatically to store uploaded student profile pictures. |
| `PROJECT_GUIDE.md` | This guide. |

---

## 3. Database Tables (`database.py`)

When the app starts, `init_db()` creates 5 tables if they do not already exist:

1. **`admins`** — login accounts (`username`, salted-hashed `password`, `full_name`, `role`).
2. **`courses`** — degree programs (`code`, `name`, `department`, `duration`, `seats`).
3. **`students`** — student profiles (`roll_no`, `name`, `email`, `phone`, `department`, `year`, `address`, `photo_path`, `created_at`).
4. **`attendance`** — daily status per student (`student_id`, `date`, `status`). Linked to `students` with `ON DELETE CASCADE`, so deleting a student removes their attendance automatically.
5. **`activities`** — simple log of recent actions shown on the dashboard.

**Default demo logins (automatically seeded on first run, stored as PBKDF2-SHA256 hashes):**
- **Admin:** `admin` / `admin123`
- **Faculty:** `faculty` / `faculty123`
- **Student:** `student` / `student123` (linked to `CE2401`)

---

## 4. Pages in the App (`main.py`)

1. **Login Window** — checks username and password using `db.verify_login()`.
2. **Dashboard** — shows 4 KPI cards (Total Students, Total Courses, Present Today, Absent Today), a department enrollment bar chart, today's attendance donut chart, recent registrations, and recent activities.
3. **Students** — search by name/roll number/email, filter by department, view a circular-avatar profile popup, edit, or delete records.
4. **Add / Edit Student** — form to create or update a student profile and upload a photo.
5. **Attendance** — toggle each student between `Present` and `Absent` for today and save.
6. **Courses** — add new courses or delete existing ones.
7. **Reports** — export the full student directory to a CSV spreadsheet.
8. **Settings** — update the logged-in admin's display name or password.

---

## 5. Step-by-Step Progress & Roadmap

### Step 1: Set Up Project Properly ✅
- Added `requirements.txt` with `customtkinter`, `pillow`, and `matplotlib`.
- Checked Python environment (note: `pillow` and `matplotlib` still need to be installed with `pip install -r requirements.txt`).

### Step 2: Fix Hidden Bugs & Safety Issues ✅
- **Password hashing** (`database.py`): replaced plaintext password storage with salted `PBKDF2-HMAC-SHA256` hashing using Python's built-in `hashlib` and `hmac`. Existing plaintext passwords are automatically upgraded on login.
- **Foreign keys enabled** (`database.py`): added `PRAGMA foreign_keys = ON` in `get_connection()` so deleting a student also deletes their attendance records.
- **Fixed file paths** (`database.py` & `main.py`): anchored `college_erp.db` and `student_photos/` to the script's folder instead of the current working directory.
- **Unique photo names** (`main.py`): renamed uploaded photos using the student's roll number + a short random ID so two `photo.jpg` uploads never overwrite each other.
- **Clean logout loop** (`main.py`): replaced recursive `launch_app()` calls with a clean `while True` loop.

### Step 3: Strengthen Existing Features ✅
- **Attendance date picker** (`main.py`): load and save attendance for any `YYYY-MM-DD` date, with a quick **Today** button and date validation.
- **Attendance percentage** (`database.py` & `main.py`): shows each student's attendance `%` and `(present/total)` count in their profile popup (green if ≥75%, red if <75%).
- **Dynamic departments** (`database.py` & `main.py`): department dropdowns in Students, Add/Edit Student, and Courses now pull directly from the `courses` table via `get_departments()`.
- **Stricter validation** (`main.py`): roll numbers are trimmed and uppercased automatically; emails and 10–15 digit phone numbers are validated before saving.
- **Attendance CSV export** (`database.py` & `main.py`): added a second export card on the Reports page to download attendance records for all dates or one specific date.

### Step 4: Standout ERP Features ✅
- **Role-based Login (`database.py` & `main.py`):** Added 3 roles with separate permissions and sidebars:
  - **Admin** (`admin` / `admin123`): full access to Students, Add/Edit/Delete, Attendance, Fees, Courses, Reports, and Settings.
  - **Faculty** (`faculty` / `faculty123`): Dashboard, view-only Students/Fees/Courses, Attendance marking, Reports, and Settings.
  - **Student** (`student` / `student123`, linked to `CE2401`): personal Dashboard, **My Attendance** history, **My Fees** details, and Settings.
- **Fees Management (`database.py` & `main.py`):**
  - Added a `fees` table (`student_id`, `total_amount`, `paid_amount`, `due_date`, `status`, `updated_at`) with automatic `ON DELETE CASCADE`.
  - Added KPI cards (Total Expected, Collected, Pending Amount, Pending Accounts), status filter (`All` / `Paid` / `Partial` / `Pending`), Admin-only add/update form, `+ Pay` popup, delete button, and **Fees CSV export** on the Reports page.

### Step 5: Code Organization & Documentation ✅
- Added a submission-ready `README.md` with features, role table, setup instructions, project structure, and quick viva summary.
- Manually walk through each flow once dependencies are installed: admin/faculty/student logins, CRUD, photo upload, attendance, fees payment, CSV exports, settings, and logout.
- *(Optional future upgrade)* Split `main.py` into a `ui/` folder with one file per page if you add more modules later.

---

## 6. How to Run the App

1. Open a terminal inside `College_ERP`.
2. Install the required libraries:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the app:
   ```powershell
   python main.py
   ```
4. Sign in with `admin` / `admin123`.
