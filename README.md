# Apex College ERP — Student Management System

A desktop **College ERP** application built with Python, **CustomTkinter**, and **SQLite** for managing students, courses, attendance, fees, and CSV reports with role-based access control.

---

## Features

- **Role-Based Login** (salted PBKDF2-SHA256 password hashing)
  - **Admin** — Full access to Students, Add/Edit/Delete, Attendance, Fees, Courses, Reports, and Settings.
  - **Faculty** — Dashboard, Attendance marking, Reports, Settings, and view-only access to Students, Fees, and Courses.
  - **Student** — Personal Dashboard, **My Attendance** history, **My Fees** details, and Settings.
- **Dashboard & Analytics** — KPI summary cards, enrollment-by-department bar chart, and today's attendance donut chart (Matplotlib).
- **Student Directory** — Search by name/roll number/email, filter by department (dynamically loaded from `courses`), circular-avatar profile popup with attendance %, photo upload (unique filenames), edit, and delete (with cascading cleanup).
- **Attendance Management** — Mark and update attendance for any `YYYY-MM-DD` date with a **Today** shortcut.
- **Fees Management** — KPI cards (Expected, Collected, Pending, Pending Accounts), status filter (`Paid` / `Partial` / `Pending`), add/update fee records, record partial or full payments, and delete records.
- **Courses Management** — Add and delete courses and departments.
- **Reports & CSV Export** — Export **Students**, **Attendance** (all dates or a single day), and **Fees** reports to CSV.
- **Settings** — Update display name and password.

---

## Demo Login Credentials

Accounts are automatically seeded on the first run:

| Role | Username | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Full ERP access |
| **Faculty** | `faculty` | `faculty123` | Attendance & view-only records |
| **Student** | `student` | `student123` | Linked to student `CE2401` |

---

## Tech Stack

- **Python 3.x**
- **CustomTkinter** — Modern desktop GUI
- **SQLite (`sqlite3`)** — Local database with foreign keys enabled
- **Pillow (`PIL`)** — Student photo resizing and circular cropping
- **Matplotlib** — Embedded dashboard charts

---

## How to Run

1. Open a terminal inside the `College_ERP` folder.
2. Install the dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Launch the application:
   ```powershell
   python main.py
   ```

`college_erp.db` and `student_photos/` are created automatically on the first run inside the project folder.

---

## Project Structure

```text
College_ERP/
├── main.py             # CustomTkinter GUI (login, roles, dashboard, all pages)
├── database.py         # SQLite schema, password hashing, migrations, CRUD helpers
├── requirements.txt    # Python package dependencies
├── PROJECT_GUIDE.md    # Beginner-friendly walkthrough and roadmap
└── README.md           # Project overview and setup instructions
```

---

## How It Works (Quick Viva Summary)

1. The user interacts with the **UI** in `main.py` (login, forms, buttons, charts).
2. `main.py` calls a helper function in `database.py`.
3. `database.py` runs parameterized SQL queries against `college_erp.db` (with `PRAGMA foreign_keys = ON`) and returns the results to update the screen.

For a deeper walkthrough of each table and screen, see [PROJECT_GUIDE.md](PROJECT_GUIDE.md).
