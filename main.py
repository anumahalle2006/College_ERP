import os
import shutil
import csv
import uuid
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import database as db

# ---------------------------------------------------------
# DESIGN THEME (SaaS Admin Palette)
# ---------------------------------------------------------
COLORS = {
    "sidebar": "#0F172A",          # Dark Navy Blue
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#2563EB",   # Primary Blue
    "bg_main": "#F1F5F9",          # Soft Light Grey
    "card": "#FFFFFF",             # Crisp White
    "text_dark": "#0F172A",
    "text_muted": "#64748B",
    "border": "#E2E8F0",
    "primary": "#2563EB",          # Blue Accent
    "primary_hover": "#1D4ED8",
    "purple": "#7C3AED",           # Purple Accent
    "purple_hover": "#6D28D9",
    "success": "#10B981",          # Emerald Green
    "danger": "#EF4444",           # Rose Red
    "warning": "#F59E0B",          # Amber
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "student_photos")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


def make_circular_image(path, size=(90, 90)):
    """Loads an image and crops it into a clean circular avatar using Pillow."""
    try:
        img = Image.open(path).convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    except Exception:
        img = Image.new("RGBA", size, (37, 99, 235, 255))
        draw = ImageDraw.Draw(img)
        draw.ellipse((15, 15, size[0] - 15, size[1] - 15), fill=(255, 255, 255, 180))

    mask = Image.new("L", size, 0)
    draw_mask = ImageDraw.Draw(mask)
    draw_mask.ellipse((0, 0, size[0], size[1]), fill=255)
    img.putalpha(mask)
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)


# ---------------------------------------------------------
# LOGIN WINDOW
# ---------------------------------------------------------
class LoginWindow(ctk.CTk):
    def __init__(self, on_login_success):
        super().__init__()
        self.on_login_success = on_login_success
        self.title("Apex College ERP — Admin Login")
        self.geometry("460x540")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["sidebar"])

        card = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=18)
        card.pack(expand=True, fill="both", padx=32, pady=38)

        ctk.CTkLabel(
            card, text="🎓", font=ctk.CTkFont(size=44)
        ).pack(pady=(34, 4))

        ctk.CTkLabel(
            card, text="Apex College ERP",
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color=COLORS["text_dark"]
        ).pack()

        ctk.CTkLabel(
            card, text="Sign in to manage students, courses & attendance",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]
        ).pack(pady=(2, 24))

        self.username_entry = ctk.CTkEntry(
            card, placeholder_text="Username (default: admin)",
            height=42, corner_radius=10, border_color=COLORS["border"]
        )
        self.username_entry.pack(fill="x", padx=34, pady=(0, 14))
        self.username_entry.insert(0, "admin")

        self.password_entry = ctk.CTkEntry(
            card, placeholder_text="Password (default: admin123)",
            show="•", height=42, corner_radius=10, border_color=COLORS["border"]
        )
        self.password_entry.pack(fill="x", padx=34, pady=(0, 18))
        self.password_entry.insert(0, "admin123")
        self.password_entry.bind("<Return>", lambda e: self.handle_login())

        self.error_label = ctk.CTkLabel(
            card, text="", text_color=COLORS["danger"], font=ctk.CTkFont(size=12)
        )
        self.error_label.pack(pady=(0, 6))

        ctk.CTkButton(
            card, text="Sign In to Dashboard", height=44, corner_radius=10,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.handle_login
        ).pack(fill="x", padx=34, pady=(0, 18))

        ctk.CTkLabel(
            card,
            text="Demo Logins:\nadmin / admin123  •  faculty / faculty123  •  student / student123",
            font=ctk.CTkFont(size=10), text_color=COLORS["text_muted"], justify="center"
        ).pack()

    def handle_login(self):
        user = self.username_entry.get().strip()
        pwd = self.password_entry.get().strip()
        admin = db.verify_login(user, pwd)
        if admin:
            self.destroy()
            self.on_login_success(admin)
        else:
            self.error_label.configure(text="Invalid username or password.")


# ---------------------------------------------------------
# MAIN COLLEGE ERP APPLICATION
# ---------------------------------------------------------
class CollegeERPApp(ctk.CTk):
    def __init__(self, admin_data):
        super().__init__()
        self.admin = admin_data
        self.role_key = self._resolve_role(admin_data.get("role", ""))
        self.selected_photo_path = ""
        self.editing_student = None

        self.title("Apex College ERP — Student Management System")
        self.geometry("1280x760")
        self.minsize(1100, 680)
        self.configure(fg_color=COLORS["bg_main"])

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.build_sidebar()
        self.build_topbar()

        # Content Container
        self.content_area = ctk.CTkFrame(self, fg_color=COLORS["bg_main"], corner_radius=0)
        self.content_area.grid(row=1, column=1, sticky="nsew", padx=20, pady=(10, 20))

        self.show_page("dashboard")

    @staticmethod
    def _resolve_role(role_text):
        low = (role_text or "").lower()
        if "student" in low:
            return "student"
        if "faculty" in low:
            return "faculty"
        return "admin"

    # ---------------- SIDEBAR ----------------
    def build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=235, corner_radius=0, fg_color=COLORS["sidebar"])
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # College Brand Logo
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(24, 28))

        ctk.CTkLabel(
            brand, text="🎓  APEX ERP",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#FFFFFF"
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand, text="College Management System",
            font=ctk.CTkFont(size=11), text_color="#94A3B8"
        ).pack(anchor="w", padx=(34, 0))

        self.nav_buttons = {}
        if self.role_key == "student":
            menu_items = [
                ("dashboard", "📊  My Dashboard"),
                ("my_attendance", "✅  My Attendance"),
                ("my_fees", "💳  My Fees"),
                ("settings", "⚙️  Settings"),
            ]
        elif self.role_key == "faculty":
            menu_items = [
                ("dashboard", "📊  Dashboard"),
                ("students", "👨‍🎓  Students"),
                ("attendance", "✅  Attendance"),
                ("fees", "💳  Fees"),
                ("courses", "📚  Courses"),
                ("reports", "📄  Reports"),
                ("settings", "⚙️  Settings"),
            ]
        else:
            menu_items = [
                ("dashboard", "📊  Dashboard"),
                ("students", "👨‍🎓  Students"),
                ("add_student", "➕  Add Student"),
                ("attendance", "✅  Attendance"),
                ("fees", "💳  Fees"),
                ("courses", "📚  Courses"),
                ("reports", "📄  Reports"),
                ("settings", "⚙️  Settings"),
            ]

        for key, label in menu_items:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w", height=42, corner_radius=10,
                fg_color="transparent", hover_color=COLORS["sidebar_hover"],
                text_color="#CBD5E1", font=ctk.CTkFont(size=13, weight="normal"),
                command=lambda k=key: self.show_page(k)
            )
            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[key] = btn

        # Spacer & Logout
        ctk.CTkFrame(self.sidebar, fg_color="transparent").pack(expand=True, fill="both")

        ctk.CTkButton(
            self.sidebar, text="🚪  Logout", anchor="w", height=42, corner_radius=10,
            fg_color="#1E293B", hover_color=COLORS["danger"],
            text_color="#F8FAFC", font=ctk.CTkFont(size=13, weight="bold"),
            command=self.logout
        ).pack(fill="x", padx=14, pady=(0, 22))

    # ---------------- TOP BAR ----------------
    def build_topbar(self):
        topbar = ctk.CTkFrame(self, height=70, corner_radius=0, fg_color=COLORS["card"])
        topbar.grid(row=0, column=1, sticky="ew")
        topbar.grid_propagate(False)

        self.welcome_label = ctk.CTkLabel(
            topbar,
            text=f"Welcome back, {self.admin['full_name']} 👋",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text_dark"]
        )
        self.welcome_label.pack(side="left", padx=24)

        # Right side controls
        right = ctk.CTkFrame(topbar, fg_color="transparent")
        right.pack(side="right", padx=24)

        if self.role_key != "student":
            self.top_search = ctk.CTkEntry(
                right, placeholder_text="Search students by name or roll no...",
                width=260, height=36, corner_radius=18,
                fg_color=COLORS["bg_main"], border_color=COLORS["border"]
            )
            self.top_search.pack(side="left", padx=(0, 14))
            self.top_search.bind("<Return>", lambda e: self.global_search())

        ctk.CTkButton(
            right, text="🔔", width=36, height=36, corner_radius=18,
            fg_color=COLORS["bg_main"], hover_color=COLORS["border"],
            text_color=COLORS["text_dark"],
            command=lambda: messagebox.showinfo("Notifications", "All systems running smoothly.\nNo pending alerts.")
        ).pack(side="left", padx=(0, 12))

        avatar = make_circular_image("", size=(34, 34))
        ctk.CTkLabel(right, image=avatar, text="").pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            right, text=self.admin["role"],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_muted"]
        ).pack(side="left")

    def global_search(self):
        query = self.top_search.get().strip()
        self.show_page("students", search_query=query)

    # ---------------- NAVIGATION ----------------
    def clear_content(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    def set_active_nav(self, active_key):
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.configure(
                    fg_color=COLORS["sidebar_active"], text_color="#FFFFFF",
                    font=ctk.CTkFont(size=13, weight="bold")
                )
            else:
                btn.configure(
                    fg_color="transparent", text_color="#CBD5E1",
                    font=ctk.CTkFont(size=13, weight="normal")
                )

    def show_page(self, page, **kwargs):
        self.clear_content()
        self.set_active_nav(page)

        if page == "dashboard":
            if self.role_key == "student":
                self.render_student_dashboard()
            else:
                self.render_dashboard()
        elif page == "students" and self.role_key != "student":
            self.render_students_page(kwargs.get("search_query", ""))
        elif page == "add_student" and self.role_key == "admin":
            self.editing_student = kwargs.get("student")
            self.render_add_student_page()
        elif page == "attendance" and self.role_key != "student":
            self.render_attendance_page(kwargs.get("date"))
        elif page == "fees" and self.role_key != "student":
            self.render_fees_page(kwargs.get("status", "All"))
        elif page == "my_fees" and self.role_key == "student":
            self.render_my_fees_page()
        elif page == "my_attendance" and self.role_key == "student":
            self.render_my_attendance_page()
        elif page == "courses" and self.role_key != "student":
            self.render_courses_page()
        elif page == "reports" and self.role_key != "student":
            self.render_reports_page()
        elif page == "settings":
            self.render_settings_page()

    # =========================================================
    # PAGE 1: DASHBOARD
    # =========================================================
    def render_dashboard(self):
        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        total_s, total_c, present, absent = db.get_dashboard_stats()

        # Stats Cards Row
        cards_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        cards_frame.pack(fill="x", pady=(0, 16))
        for i in range(4):
            cards_frame.grid_columnconfigure(i, weight=1)

        stats = [
            ("Total Students", str(total_s), "👨‍🎓", COLORS["primary"]),
            ("Total Courses", str(total_c), "📚", COLORS["purple"]),
            ("Present Today", str(present), "✅", COLORS["success"]),
            ("Absent Today", str(absent), "❌", COLORS["danger"]),
        ]

        for idx, (title, value, icon, accent) in enumerate(stats):
            card = ctk.CTkFrame(cards_frame, fg_color=COLORS["card"], corner_radius=14, height=110)
            card.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0 if idx == 3 else 8))
            card.pack_propagate(False)

            bar = ctk.CTkFrame(card, fg_color=accent, width=5, corner_radius=4)
            bar.pack(side="left", fill="y", pady=16, padx=(14, 12))

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(side="left", fill="both", expand=True, pady=18)

            ctk.CTkLabel(
                info, text=title, font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_muted"]
            ).pack(anchor="w")
            ctk.CTkLabel(
                info, text=value, font=ctk.CTkFont(size=28, weight="bold"),
                text_color=COLORS["text_dark"]
            ).pack(anchor="w")

            ctk.CTkLabel(card, text=icon, font=ctk.CTkFont(size=26)).pack(side="right", padx=18)

        # Charts Row
        charts_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        charts_frame.pack(fill="x", pady=(0, 16))
        charts_frame.grid_columnconfigure(0, weight=3)
        charts_frame.grid_columnconfigure(1, weight=2)

        # Bar Chart: Enrollment by Department
        bar_card = ctk.CTkFrame(charts_frame, fg_color=COLORS["card"], corner_radius=14)
        bar_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(
            bar_card, text="Student Enrollment by Department",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=18, pady=(14, 0))

        dept_data = db.get_enrollment_by_dept()
        depts = [d[0] for d in dept_data] if dept_data else ["No Data"]
        counts = [d[1] for d in dept_data] if dept_data else [0]

        fig1, ax1 = plt.subplots(figsize=(5.5, 2.7), dpi=100)
        fig1.patch.set_facecolor("#FFFFFF")
        ax1.bar(depts, counts, color=COLORS["primary"], width=0.55)
        ax1.set_facecolor("#FFFFFF")
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)
        ax1.spines["left"].set_color("#CBD5E1")
        ax1.spines["bottom"].set_color("#CBD5E1")
        ax1.tick_params(axis="x", labelsize=8, colors="#475569")
        ax1.tick_params(axis="y", labelsize=8, colors="#475569")
        fig1.tight_layout()

        canvas1 = FigureCanvasTkAgg(fig1, master=bar_card)
        canvas1.draw()
        canvas1.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=10)
        plt.close(fig1)

        # Donut Chart: Attendance Overview
        pie_card = ctk.CTkFrame(charts_frame, fg_color=COLORS["card"], corner_radius=14)
        pie_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ctk.CTkLabel(
            pie_card, text="Attendance Overview (Today)",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=18, pady=(14, 0))

        fig2, ax2 = plt.subplots(figsize=(3.5, 2.7), dpi=100)
        fig2.patch.set_facecolor("#FFFFFF")
        vals = [present, absent] if (present + absent) > 0 else [1, 0]
        labels = ["Present", "Absent"] if (present + absent) > 0 else ["No Data", ""]
        colors = [COLORS["success"], COLORS["danger"]] if (present + absent) > 0 else ["#E2E8F0", "#E2E8F0"]
        ax2.pie(vals, labels=labels, autopct="%1.0f%%", colors=colors,
                wedgeprops=dict(width=0.45), textprops={"fontsize": 9})
        fig2.tight_layout()

        canvas2 = FigureCanvasTkAgg(fig2, master=pie_card)
        canvas2.draw()
        canvas2.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=10)
        plt.close(fig2)

        # Bottom Row: Recent Registrations & Recent Activities
        bottom = ctk.CTkFrame(scroll, fg_color="transparent")
        bottom.pack(fill="x")
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)

        reg_card = ctk.CTkFrame(bottom, fg_color=COLORS["card"], corner_radius=14)
        reg_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ctk.CTkLabel(
            reg_card, text="Recent Student Registrations",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=18, pady=(14, 10))

        for s in db.get_students()[:5]:
            row = ctk.CTkFrame(reg_card, fg_color=COLORS["bg_main"], corner_radius=8)
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(
                row, text=f"{s['roll_no']}  •  {s['name']}",
                font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_dark"]
            ).pack(side="left", padx=12, pady=8)
            ctk.CTkLabel(
                row, text=f"{s['department']} | {s['year']}",
                font=ctk.CTkFont(size=11), text_color=COLORS["purple"]
            ).pack(side="right", padx=12)

        act_card = ctk.CTkFrame(bottom, fg_color=COLORS["card"], corner_radius=14)
        act_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(
            act_card, text="Recent Activities",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=18, pady=(14, 10))

        for act in db.get_recent_activities(5):
            row = ctk.CTkFrame(act_card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(
                row, text=f"• {act['message']}", font=ctk.CTkFont(size=12),
                text_color=COLORS["text_dark"], anchor="w", justify="left"
            ).pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(
                row, text=act["timestamp"], font=ctk.CTkFont(size=10),
                text_color=COLORS["text_muted"]
            ).pack(side="right")

    # =========================================================
    # PAGE 2: STUDENTS LIST (SEARCH, FILTER, VIEW, EDIT, DELETE)
    # =========================================================
    def render_students_page(self, search_query=""):
        header = ctk.CTkFrame(self.content_area, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            header, text="Student Directory",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left")

        if self.role_key == "admin":
            ctk.CTkButton(
                header, text="➕ Add New Student", height=36, corner_radius=10,
                fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                command=lambda: self.show_page("add_student")
            ).pack(side="right")

        # Search & Filter Toolbar
        toolbar = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 12))

        self.st_search = ctk.CTkEntry(
            toolbar, placeholder_text="Search name, roll number, or email...",
            width=300, height=36, corner_radius=8
        )
        self.st_search.pack(side="left", padx=14, pady=12)
        if search_query:
            self.st_search.insert(0, search_query)

        depts = ["All"] + db.get_departments()
        self.st_dept = ctk.CTkComboBox(
            toolbar, values=depts,
            width=160, height=36, corner_radius=8
        )
        self.st_dept.pack(side="left", padx=(0, 10))
        self.st_dept.set("All")

        ctk.CTkButton(
            toolbar, text="Apply Filter", height=36, corner_radius=8,
            fg_color=COLORS["purple"], hover_color=COLORS["purple_hover"],
            command=self.refresh_student_table
        ).pack(side="left")

        # Table Container
        self.table_frame = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        self.table_frame.pack(fill="both", expand=True)

        self.refresh_student_table()

    def refresh_student_table(self):
        for w in self.table_frame.winfo_children():
            w.destroy()

        # Table Header
        hdr = ctk.CTkFrame(self.table_frame, fg_color=COLORS["bg_main"], corner_radius=8)
        hdr.pack(fill="x", padx=10, pady=(10, 6))
        cols = [("Roll No", 90), ("Name", 180), ("Department", 120), ("Year", 110), ("Phone", 120), ("Actions", 210)]
        for text, w in cols:
            ctk.CTkLabel(
                hdr, text=text, width=w, anchor="w",
                font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_muted"]
            ).pack(side="left", padx=8, pady=8)

        students = db.get_students(self.st_search.get().strip(), self.st_dept.get())
        if not students:
            ctk.CTkLabel(
                self.table_frame, text="No students found.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"]
            ).pack(pady=30)
            return

        for s in students:
            row = ctk.CTkFrame(self.table_frame, fg_color="#FFFFFF", corner_radius=8)
            row.pack(fill="x", padx=10, pady=3)

            ctk.CTkLabel(row, text=s["roll_no"], width=90, anchor="w",
                         font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["primary"]).pack(side="left", padx=8, pady=8)
            ctk.CTkLabel(row, text=s["name"], width=180, anchor="w",
                         font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=s["department"], width=120, anchor="w",
                         font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=s["year"], width=110, anchor="w",
                         font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=s["phone"], width=120, anchor="w",
                         font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]).pack(side="left", padx=8)

            actions = ctk.CTkFrame(row, fg_color="transparent")
            actions.pack(side="left", padx=8)

            ctk.CTkButton(
                actions, text="View", width=55, height=28, corner_radius=6,
                fg_color=COLORS["bg_main"], text_color=COLORS["text_dark"],
                hover_color=COLORS["border"],
                command=lambda st=s: self.open_profile_popup(st)
            ).pack(side="left", padx=3)

            if self.role_key == "admin":
                ctk.CTkButton(
                    actions, text="Edit", width=55, height=28, corner_radius=6,
                    fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                    command=lambda st=s: self.show_page("add_student", student=st)
                ).pack(side="left", padx=3)

                ctk.CTkButton(
                    actions, text="Delete", width=60, height=28, corner_radius=6,
                    fg_color=COLORS["danger"], hover_color="#DC2626",
                    command=lambda st=s: self.confirm_delete_student(st)
                ).pack(side="left", padx=3)

    def open_profile_popup(self, student):
        win = ctk.CTkToplevel(self)
        win.title(f"Profile — {student['name']}")
        win.geometry("420x460")
        win.configure(fg_color=COLORS["card"])
        win.grab_set()

        avatar = make_circular_image(student.get("photo_path", ""), size=(96, 96))
        ctk.CTkLabel(win, image=avatar, text="").pack(pady=(24, 10))
        ctk.CTkLabel(win, text=student["name"], font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLORS["text_dark"]).pack()
        ctk.CTkLabel(win, text=f"{student['roll_no']}  •  {student['department']}",
                     font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["primary"]).pack(pady=(2, 16))

        present_cnt, total_cnt, att_pct = db.get_student_attendance_summary(student["id"])
        att_text = f"{att_pct}% ({present_cnt}/{total_cnt})" if total_cnt > 0 else "No records yet"
        att_color = COLORS["success"] if att_pct >= 75 else COLORS["danger"]

        details = [
            ("Email", student["email"]),
            ("Phone", student["phone"]),
            ("Year", student["year"]),
            ("Address", student["address"] or "Not provided"),
            ("Registered", student["created_at"]),
            ("Attendance", att_text),
        ]
        box = ctk.CTkFrame(win, fg_color=COLORS["bg_main"], corner_radius=12)
        box.pack(fill="x", padx=28, pady=8)

        for k, v in details:
            r = ctk.CTkFrame(box, fg_color="transparent")
            r.pack(fill="x", padx=16, pady=6)
            ctk.CTkLabel(r, text=f"{k}:", font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=COLORS["text_muted"]).pack(side="left")
            val_color = att_color if (k == "Attendance" and total_cnt > 0) else COLORS["text_dark"]
            ctk.CTkLabel(r, text=v, font=ctk.CTkFont(size=12, weight="bold" if k == "Attendance" else "normal"),
                         text_color=val_color).pack(side="right")

        ctk.CTkButton(win, text="Close", width=120, corner_radius=8, command=win.destroy).pack(pady=18)

    def confirm_delete_student(self, student):
        if messagebox.askyesno("Confirm Delete", f"Delete record for {student['name']} ({student['roll_no']})?"):
            db.delete_student(student["id"], student["name"])
            self.refresh_student_table()

    # =========================================================
    # PAGE 3: ADD / EDIT STUDENT FORM
    # =========================================================
    def render_add_student_page(self):
        is_edit = self.editing_student is not None
        s = self.editing_student or {}
        self.selected_photo_path = s.get("photo_path", "")

        ctk.CTkLabel(
            self.content_area,
            text="Edit Student Profile" if is_edit else "Register New Student",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        card = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        card.pack(fill="both", expand=True)

        # Photo Upload Row
        photo_row = ctk.CTkFrame(card, fg_color="transparent")
        photo_row.pack(fill="x", padx=28, pady=(20, 14))

        self.photo_preview = ctk.CTkLabel(
            photo_row, image=make_circular_image(self.selected_photo_path, (82, 82)), text=""
        )
        self.photo_preview.pack(side="left", padx=(0, 18))

        ctk.CTkButton(
            photo_row, text="📷 Upload Student Photo", height=36, corner_radius=8,
            fg_color=COLORS["purple"], hover_color=COLORS["purple_hover"],
            command=self.upload_photo
        ).pack(side="left")

        # Grid Form
        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=28, pady=8)
        form.grid_columnconfigure((0, 1), weight=1)

        self.f_name = self._form_entry(form, "Full Name *", 0, 0, s.get("name", ""))
        self.f_roll = self._form_entry(form, "Roll Number *", 0, 1, s.get("roll_no", ""))
        self.f_email = self._form_entry(form, "Email Address *", 1, 0, s.get("email", ""))
        self.f_phone = self._form_entry(form, "Phone Number *", 1, 1, s.get("phone", ""))

        # Department Dropdown
        d_frame = ctk.CTkFrame(form, fg_color="transparent")
        d_frame.grid(row=2, column=0, sticky="ew", padx=(0, 12), pady=10)
        ctk.CTkLabel(d_frame, text="Department *", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS["text_muted"]).pack(anchor="w")
        dept_values = db.get_departments()
        self.f_dept = ctk.CTkComboBox(
            d_frame, values=dept_values, height=38, corner_radius=8
        )
        self.f_dept.pack(fill="x", pady=(4, 0))
        self.f_dept.set(s.get("department", dept_values[0]))

        # Year Dropdown
        y_frame = ctk.CTkFrame(form, fg_color="transparent")
        y_frame.grid(row=2, column=1, sticky="ew", padx=(12, 0), pady=10)
        ctk.CTkLabel(y_frame, text="Academic Year *", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS["text_muted"]).pack(anchor="w")
        self.f_year = ctk.CTkComboBox(
            y_frame, values=["First Year", "Second Year", "Third Year", "Final Year"], height=38, corner_radius=8
        )
        self.f_year.pack(fill="x", pady=(4, 0))
        self.f_year.set(s.get("year", "Third Year"))

        # Address
        a_frame = ctk.CTkFrame(card, fg_color="transparent")
        a_frame.pack(fill="x", padx=28, pady=10)
        ctk.CTkLabel(a_frame, text="Address", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS["text_muted"]).pack(anchor="w")
        self.f_address = ctk.CTkTextbox(a_frame, height=70, corner_radius=8, border_width=1, border_color=COLORS["border"])
        self.f_address.pack(fill="x", pady=(4, 0))
        if s.get("address"):
            self.f_address.insert("1.0", s["address"])

        # Buttons
        btns = ctk.CTkFrame(card, fg_color="transparent")
        btns.pack(fill="x", padx=28, pady=20)

        ctk.CTkButton(
            btns, text="Update Student" if is_edit else "Save Student Record",
            height=42, width=190, corner_radius=10,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.save_student_form
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            btns, text="Cancel", height=42, width=110, corner_radius=10,
            fg_color=COLORS["bg_main"], text_color=COLORS["text_dark"],
            hover_color=COLORS["border"],
            command=lambda: self.show_page("students")
        ).pack(side="left")

    def _form_entry(self, parent, label, row, col, default=""):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=row, column=col, sticky="ew", padx=(0 if col == 0 else 12, 12 if col == 0 else 0), pady=10)
        ctk.CTkLabel(box, text=label, font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS["text_muted"]).pack(anchor="w")
        entry = ctk.CTkEntry(box, height=38, corner_radius=8)
        entry.pack(fill="x", pady=(4, 0))
        if default:
            entry.insert(0, default)
        return entry

    def upload_photo(self):
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg")])
        if path:
            ext = os.path.splitext(path)[1].lower() or ".png"
            roll = self.f_roll.get().strip().upper()
            safe_name = "".join(c for c in roll if c.isalnum() or c in ("-", "_"))
            filename = f"{safe_name}_{uuid.uuid4().hex[:6]}{ext}" if safe_name else f"{uuid.uuid4().hex}{ext}"
            dest = os.path.join(UPLOAD_DIR, filename)
            shutil.copy(path, dest)
            self.selected_photo_path = dest
            self.photo_preview.configure(image=make_circular_image(dest, (82, 82)))

    def save_student_form(self):
        name = self.f_name.get().strip()
        roll = self.f_roll.get().strip().upper()
        email = self.f_email.get().strip()
        phone = self.f_phone.get().strip()
        dept = self.f_dept.get().strip()
        year = self.f_year.get()
        address = self.f_address.get("1.0", "end").strip()

        if not all([name, roll, email, phone, dept]):
            messagebox.showerror("Validation Error", "Please fill in all required (*) fields.")
            return
        if "@" not in email or "." not in email.split("@")[-1]:
            messagebox.showerror("Validation Error", "Please enter a valid email address.")
            return
        digits_only = "".join(c for c in phone if c.isdigit())
        if len(digits_only) < 10 or len(digits_only) > 15:
            messagebox.showerror("Validation Error", "Phone number must contain 10 to 15 digits.")
            return

        if self.editing_student:
            ok, msg = db.update_student(
                self.editing_student["id"], roll, name, email, phone, dept, year, address, self.selected_photo_path
            )
        else:
            ok, msg = db.add_student(roll, name, email, phone, dept, year, address, self.selected_photo_path)

        if ok:
            messagebox.showinfo("Success", msg)
            self.editing_student = None
            self.show_page("students")
        else:
            messagebox.showerror("Error", msg)

    # =========================================================
    # PAGE 4: ATTENDANCE MANAGEMENT
    # =========================================================
    def render_attendance_page(self, selected_date=None):
        today = datetime.now().strftime("%Y-%m-%d")
        self.att_date = selected_date or today

        header = ctk.CTkFrame(self.content_area, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            header, text=f"Attendance Management ({self.att_date})",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left")

        # Date Picker Toolbar
        toolbar = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        toolbar.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            toolbar, text="Select Date (YYYY-MM-DD):",
            font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_muted"]
        ).pack(side="left", padx=(14, 8), pady=12)

        self.att_date_entry = ctk.CTkEntry(toolbar, width=150, height=34, corner_radius=8)
        self.att_date_entry.pack(side="left", padx=(0, 8))
        self.att_date_entry.insert(0, self.att_date)

        ctk.CTkButton(
            toolbar, text="Load Date", height=34, width=95, corner_radius=8,
            fg_color=COLORS["purple"], hover_color=COLORS["purple_hover"],
            command=self.load_attendance_date
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            toolbar, text="Today", height=34, width=75, corner_radius=8,
            fg_color=COLORS["bg_main"], text_color=COLORS["text_dark"],
            hover_color=COLORS["border"],
            command=lambda: self.show_page("attendance", date=today)
        ).pack(side="left")

        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        scroll.pack(fill="both", expand=True)

        records = db.get_attendance_for_date(self.att_date)
        self.att_vars = {}

        if not records:
            ctk.CTkLabel(
                scroll, text="No students found. Add students first to mark attendance.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"]
            ).pack(pady=30)
            return

        for r in records:
            row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_main"], corner_radius=8)
            row.pack(fill="x", padx=14, pady=5)

            ctk.CTkLabel(row, text=f"{r['roll_no']}  —  {r['name']} ({r['department']})",
                         font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["text_dark"]).pack(side="left", padx=14, pady=12)

            var = ctk.StringVar(value=r["status"] if r["status"] != "Not Marked" else "Present")
            self.att_vars[r["id"]] = var

            ctk.CTkSegmentedButton(
                row, values=["Present", "Absent"], variable=var,
                selected_color=COLORS["primary"], selected_hover_color=COLORS["primary_hover"]
            ).pack(side="right", padx=14)

        ctk.CTkButton(
            self.content_area, text=f"Save Attendance ({self.att_date})", height=42, corner_radius=10,
            fg_color=COLORS["success"], hover_color="#059669",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self.save_attendance(self.att_date)
        ).pack(anchor="e", pady=(12, 0))

    def load_attendance_date(self):
        raw_date = self.att_date_entry.get().strip()
        try:
            datetime.strptime(raw_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Invalid Date", "Please enter a valid date in YYYY-MM-DD format.")
            return
        self.show_page("attendance", date=raw_date)

    def save_attendance(self, date_str):
        for sid, var in self.att_vars.items():
            db.mark_attendance(sid, date_str, var.get())
        db.log_activity(f"Saved attendance for {date_str}.")
        messagebox.showinfo("Saved", f"Attendance for {date_str} has been updated successfully!")

    # =========================================================
    # PAGE 5: COURSES MANAGEMENT
    # =========================================================
    def render_courses_page(self):
        ctk.CTkLabel(
            self.content_area, text="Courses & Departments",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        # Add Course Bar (Admin only)
        if self.role_key == "admin":
            form = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
            form.pack(fill="x", pady=(0, 12))

            self.c_code = ctk.CTkEntry(form, placeholder_text="Code (e.g. DS601)", width=120, height=36)
            self.c_code.pack(side="left", padx=10, pady=12)
            self.c_name = ctk.CTkEntry(form, placeholder_text="Course Name", width=260, height=36)
            self.c_name.pack(side="left", padx=6)
            self.c_dept = ctk.CTkComboBox(form, values=db.get_departments(), width=140, height=36)
            self.c_dept.pack(side="left", padx=6)
            self.c_dur = ctk.CTkEntry(form, placeholder_text="Duration", width=110, height=36)
            self.c_dur.pack(side="left", padx=6)
            self.c_dur.insert(0, "4 Years")
            self.c_seats = ctk.CTkEntry(form, placeholder_text="Seats", width=80, height=36)
            self.c_seats.pack(side="left", padx=6)
            self.c_seats.insert(0, "60")

            ctk.CTkButton(
                form, text="+ Add Course", height=36, corner_radius=8,
                fg_color=COLORS["primary"], command=self.add_course_action
            ).pack(side="left", padx=10)

        # Course List
        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        scroll.pack(fill="both", expand=True)

        for c in db.get_courses():
            row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_main"], corner_radius=8)
            row.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(row, text=f"{c['code']}  •  {c['name']}",
                         font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["text_dark"]).pack(side="left", padx=14, pady=12)
            ctk.CTkLabel(row, text=f"{c['department']} | {c['duration']} | {c['seats']} Seats",
                         font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]).pack(side="left", padx=14)
            if self.role_key == "admin":
                ctk.CTkButton(
                    row, text="Delete", width=70, height=28, fg_color=COLORS["danger"],
                    command=lambda cid=c["id"], code=c["code"]: (db.delete_course(cid, code), self.show_page("courses"))
                ).pack(side="right", padx=14)

    def add_course_action(self):
        code, name, dept, dur, seats = (
            self.c_code.get().strip(), self.c_name.get().strip(),
            self.c_dept.get(), self.c_dur.get().strip(), self.c_seats.get().strip()
        )
        if not code or not name or not seats.isdigit():
            messagebox.showerror("Validation Error", "Enter valid course code, name, and numeric seats.")
            return
        ok, msg = db.add_course(code, name, dept, dur, seats)
        if ok:
            self.show_page("courses")
        else:
            messagebox.showerror("Error", msg)

    # =========================================================
    # PAGE 6: REPORTS (CSV EXPORT)
    # =========================================================
    def render_reports_page(self):
        ctk.CTkLabel(
            self.content_area, text="Reports & Data Export",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        card = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(
            card, text="Export Student Directory to CSV",
            font=ctk.CTkFont(size=15, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            card, text="Download a complete spreadsheet of all registered students for college records.",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=24, pady=(0, 16))

        ctk.CTkButton(
            card, text="⬇️  Export Students CSV", height=40, corner_radius=10,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            command=self.export_students_csv
        ).pack(anchor="w", padx=24, pady=(0, 22))

        # Attendance Export Card
        att_card = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        att_card.pack(fill="x", pady=8)

        ctk.CTkLabel(
            att_card, text="Export Attendance Report to CSV",
            font=ctk.CTkFont(size=15, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            att_card, text="Leave date blank to export all attendance records, or enter YYYY-MM-DD for a single day.",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=24, pady=(0, 12))

        row = ctk.CTkFrame(att_card, fg_color="transparent")
        row.pack(anchor="w", padx=24, pady=(0, 22))

        self.rep_att_date = ctk.CTkEntry(
            row, placeholder_text="YYYY-MM-DD (optional)", width=180, height=40, corner_radius=8
        )
        self.rep_att_date.pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            row, text="⬇️  Export Attendance CSV", height=40, corner_radius=10,
            fg_color=COLORS["purple"], hover_color=COLORS["purple_hover"],
            command=self.export_attendance_csv
        ).pack(side="left")

        # Fees Export Card
        fee_card = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        fee_card.pack(fill="x", pady=8)

        ctk.CTkLabel(
            fee_card, text="Export Fees Report to CSV",
            font=ctk.CTkFont(size=15, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=24, pady=(20, 4))
        ctk.CTkLabel(
            fee_card, text="Download total, paid, pending balances and due dates for all students.",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=24, pady=(0, 16))

        ctk.CTkButton(
            fee_card, text="⬇️  Export Fees CSV", height=40, corner_radius=10,
            fg_color=COLORS["success"], hover_color="#059669",
            command=self.export_fees_csv
        ).pack(anchor="w", padx=24, pady=(0, 22))

    def export_attendance_csv(self):
        date_filter = self.rep_att_date.get().strip() or None
        if date_filter:
            try:
                datetime.strptime(date_filter, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror("Invalid Date", "Please enter a valid date in YYYY-MM-DD format or leave blank.")
                return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        rows = db.get_attendance_report(date_filter)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Date", "Roll No", "Name", "Department", "Year", "Status"])
            for r in rows:
                writer.writerow([r["date"], r["roll_no"], r["name"], r["department"], r["year"], r["status"]])
        label = date_filter if date_filter else "all dates"
        db.log_activity(f"Exported attendance report ({label}) to CSV.")
        messagebox.showinfo("Export Complete", f"Attendance report saved successfully to:\n{path}")

    def export_fees_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        rows = db.get_fees()
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Roll No", "Name", "Department", "Year", "Total", "Paid", "Pending", "Due Date", "Status", "Updated"])
            for r in rows:
                writer.writerow([
                    r["roll_no"], r["name"], r["department"], r["year"],
                    r["total_amount"], r["paid_amount"], r["pending_amount"],
                    r["due_date"], r["status"], r["updated_at"]
                ])
        db.log_activity("Exported fees report to CSV.")
        messagebox.showinfo("Export Complete", f"Fees report saved successfully to:\n{path}")

    # =========================================================
    # FEES MANAGEMENT PAGE (ADMIN FULL / FACULTY VIEW-ONLY)
    # =========================================================
    def render_fees_page(self, status_filter="All"):
        total_exp, total_col, total_pen, pen_cnt = db.get_fee_summary()

        header = ctk.CTkFrame(self.content_area, fg_color="transparent")
        header.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(
            header, text="Fees Management",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(side="left")

        filter_box = ctk.CTkComboBox(
            header, values=["All", "Paid", "Partial", "Pending"], width=140, height=34,
            command=lambda val: self.show_page("fees", status=val)
        )
        filter_box.set(status_filter)
        filter_box.pack(side="right")

        # KPI Cards
        kpi_row = ctk.CTkFrame(self.content_area, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, 12))
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1)

        kpis = [
            ("Total Expected", f"₹{total_exp:,.0f}", COLORS["primary"]),
            ("Collected", f"₹{total_col:,.0f}", COLORS["success"]),
            ("Pending Amount", f"₹{total_pen:,.0f}", COLORS["danger"]),
            ("Pending Accounts", str(pen_cnt), COLORS["warning"]),
        ]
        for idx, (label, val, accent) in enumerate(kpis):
            c = ctk.CTkFrame(kpi_row, fg_color=COLORS["card"], corner_radius=12, height=84)
            c.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 6, 0 if idx == 3 else 6))
            c.pack_propagate(False)
            ctk.CTkFrame(c, fg_color=accent, width=4, corner_radius=4).pack(side="left", fill="y", pady=12, padx=(12, 10))
            inner = ctk.CTkFrame(c, fg_color="transparent")
            inner.pack(side="left", fill="both", expand=True, pady=14)
            ctk.CTkLabel(inner, text=label, font=ctk.CTkFont(size=11, weight="bold"), text_color=COLORS["text_muted"]).pack(anchor="w")
            ctk.CTkLabel(inner, text=val, font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]).pack(anchor="w")

        # Admin-only Add / Update Fee Form
        if self.role_key == "admin":
            students = db.get_students()
            self._fee_student_map = {f"{s['roll_no']} - {s['name']}": s["id"] for s in students}
            form = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
            form.pack(fill="x", pady=(0, 12))

            self.fee_student_cb = ctk.CTkComboBox(
                form, values=list(self._fee_student_map.keys()) or ["No Students"], width=230, height=34
            )
            self.fee_student_cb.pack(side="left", padx=10, pady=12)
            self.fee_total_entry = ctk.CTkEntry(form, placeholder_text="Total (₹)", width=110, height=34)
            self.fee_total_entry.pack(side="left", padx=6)
            self.fee_paid_entry = ctk.CTkEntry(form, placeholder_text="Paid (₹)", width=110, height=34)
            self.fee_paid_entry.pack(side="left", padx=6)
            self.fee_due_entry = ctk.CTkEntry(form, placeholder_text="Due YYYY-MM-DD", width=130, height=34)
            self.fee_due_entry.pack(side="left", padx=6)
            self.fee_due_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

            ctk.CTkButton(
                form, text="Save Fee Record", height=34, corner_radius=8,
                fg_color=COLORS["primary"], command=self.save_fee_action
            ).pack(side="left", padx=10)

        # Fee Records List
        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        scroll.pack(fill="both", expand=True)

        records = db.get_fees(status=status_filter)
        if not records:
            ctk.CTkLabel(
                scroll, text="No fee records found.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"]
            ).pack(pady=30)
            return

        status_colors = {
            "Paid": COLORS["success"],
            "Partial": COLORS["warning"],
            "Pending": COLORS["danger"],
        }

        for f_rec in records:
            row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_main"], corner_radius=8)
            row.pack(fill="x", padx=12, pady=4)

            ctk.CTkLabel(
                row, text=f"{f_rec['roll_no']}  •  {f_rec['name']}",
                width=220, anchor="w", font=ctk.CTkFont(size=12, weight="bold"),
                text_color=COLORS["text_dark"]
            ).pack(side="left", padx=10, pady=10)

            ctk.CTkLabel(
                row, text=f"Paid ₹{f_rec['paid_amount']:,.0f} / ₹{f_rec['total_amount']:,.0f}",
                width=185, anchor="w", font=ctk.CTkFont(size=12), text_color=COLORS["text_dark"]
            ).pack(side="left", padx=6)

            ctk.CTkLabel(
                row, text=f"Due: {f_rec['due_date']}",
                width=120, anchor="w", font=ctk.CTkFont(size=11), text_color=COLORS["text_muted"]
            ).pack(side="left", padx=6)

            ctk.CTkLabel(
                row, text=f_rec["status"], width=70, corner_radius=6,
                fg_color=status_colors.get(f_rec["status"], COLORS["primary"]),
                text_color="#FFFFFF", font=ctk.CTkFont(size=11, weight="bold")
            ).pack(side="left", padx=8, ipady=2)

            if self.role_key == "admin":
                actions = ctk.CTkFrame(row, fg_color="transparent")
                actions.pack(side="right", padx=10)
                if f_rec["pending_amount"] > 0:
                    ctk.CTkButton(
                        actions, text="+ Pay", width=62, height=28, corner_radius=6,
                        fg_color=COLORS["success"], hover_color="#059669",
                        command=lambda rec=f_rec: self.open_payment_popup(rec)
                    ).pack(side="left", padx=3)
                ctk.CTkButton(
                    actions, text="Delete", width=60, height=28, corner_radius=6,
                    fg_color=COLORS["danger"], hover_color="#DC2626",
                    command=lambda fid=f_rec["id"], nm=f_rec["name"]: self.confirm_delete_fee(fid, nm)
                ).pack(side="left", padx=3)

    def save_fee_action(self):
        sel = self.fee_student_cb.get()
        sid = self._fee_student_map.get(sel)
        if not sid:
            messagebox.showerror("Error", "Please select a valid student.")
            return
        try:
            total = float(self.fee_total_entry.get().strip())
            paid = float(self.fee_paid_entry.get().strip() or "0")
        except ValueError:
            messagebox.showerror("Validation Error", "Total and Paid amounts must be valid numbers.")
            return
        if total <= 0 or paid < 0:
            messagebox.showerror("Validation Error", "Total must be > 0 and Paid must be ≥ 0.")
            return
        due_date = self.fee_due_entry.get().strip()
        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation Error", "Due date must be in YYYY-MM-DD format.")
            return
        ok, msg = db.save_fee_record(sid, total, paid, due_date)
        if ok:
            messagebox.showinfo("Saved", msg)
            self.show_page("fees")

    def open_payment_popup(self, fee_rec):
        win = ctk.CTkToplevel(self)
        win.title(f"Record Payment — {fee_rec['name']}")
        win.geometry("360x230")
        win.configure(fg_color=COLORS["card"])
        win.grab_set()

        ctk.CTkLabel(
            win, text=f"{fee_rec['roll_no']} • {fee_rec['name']}",
            font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(pady=(20, 4))
        ctk.CTkLabel(
            win, text=f"Pending Balance: ₹{fee_rec['pending_amount']:,.0f}",
            font=ctk.CTkFont(size=12), text_color=COLORS["danger"]
        ).pack(pady=(0, 12))

        amt_entry = ctk.CTkEntry(win, width=220, height=36, placeholder_text="Payment amount (₹)")
        amt_entry.pack(pady=(0, 14))
        amt_entry.insert(0, str(int(fee_rec["pending_amount"])))

        def submit_payment():
            try:
                amt = float(amt_entry.get().strip())
            except ValueError:
                messagebox.showerror("Error", "Enter a valid number.")
                return
            ok, msg = db.record_fee_payment(fee_rec["id"], amt)
            if ok:
                messagebox.showinfo("Success", msg)
                win.destroy()
                self.show_page("fees")
            else:
                messagebox.showerror("Error", msg)

        ctk.CTkButton(win, text="Confirm Payment", width=160, height=36, fg_color=COLORS["success"], command=submit_payment).pack()

    def confirm_delete_fee(self, fee_id, student_name):
        if messagebox.askyesno("Confirm Delete", f"Delete fee record for {student_name}?"):
            db.delete_fee_record(fee_id, student_name)
            self.show_page("fees")

    # =========================================================
    # STUDENT PORTAL VIEWS (READ-ONLY PERSONAL PAGES)
    # =========================================================
    def _get_logged_in_student(self):
        return db.get_student_by_roll(self.admin.get("roll_no"))

    def render_student_dashboard(self):
        student = self._get_logged_in_student()
        ctk.CTkLabel(
            self.content_area, text="My Student Dashboard",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        if not student:
            ctk.CTkLabel(
                self.content_area, text="No linked student profile found for this account.",
                font=ctk.CTkFont(size=13), text_color=COLORS["text_muted"]
            ).pack(pady=30)
            return

        present_cnt, total_cnt, pct = db.get_student_attendance_summary(student["id"])
        total_exp, total_col, total_pen, _ = db.get_fee_summary(student["id"])

        kpi_row = ctk.CTkFrame(self.content_area, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, 14))
        for i in range(3):
            kpi_row.grid_columnconfigure(i, weight=1)

        cards = [
            ("Attendance", f"{pct}%" if total_cnt > 0 else "N/A", f"{present_cnt}/{total_cnt} Present",
             COLORS["success"] if pct >= 75 else COLORS["danger"]),
            ("Fees Paid", f"₹{total_col:,.0f}", f"of ₹{total_exp:,.0f}", COLORS["primary"]),
            ("Fees Pending", f"₹{total_pen:,.0f}", "Clear" if total_pen == 0 else "Due",
             COLORS["success"] if total_pen == 0 else COLORS["warning"]),
        ]
        for idx, (title, val, sub, accent) in enumerate(cards):
            c = ctk.CTkFrame(kpi_row, fg_color=COLORS["card"], corner_radius=12, height=110)
            c.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 8, 0 if idx == 2 else 8))
            c.pack_propagate(False)
            ctk.CTkFrame(c, fg_color=accent, width=5, corner_radius=4).pack(side="left", fill="y", pady=16, padx=(14, 12))
            box = ctk.CTkFrame(c, fg_color="transparent")
            box.pack(side="left", fill="both", expand=True, pady=18)
            ctk.CTkLabel(box, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_muted"]).pack(anchor="w")
            ctk.CTkLabel(box, text=val, font=ctk.CTkFont(size=24, weight="bold"), text_color=COLORS["text_dark"]).pack(anchor="w")
            ctk.CTkLabel(box, text=sub, font=ctk.CTkFont(size=11), text_color=COLORS["text_muted"]).pack(anchor="w")

        profile = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        profile.pack(fill="x", pady=6)
        ctk.CTkLabel(
            profile, text=f"{student['name']}  ({student['roll_no']})",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", padx=22, pady=(18, 6))
        ctk.CTkLabel(
            profile, text=f"{student['department']}  •  {student['year']}  •  {student['email']}  •  {student['phone']}",
            font=ctk.CTkFont(size=12), text_color=COLORS["text_muted"]
        ).pack(anchor="w", padx=22, pady=(0, 18))

    def render_my_attendance_page(self):
        student = self._get_logged_in_student()
        ctk.CTkLabel(
            self.content_area, text="My Attendance History",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        scroll = ctk.CTkScrollableFrame(self.content_area, fg_color=COLORS["card"], corner_radius=12)
        scroll.pack(fill="both", expand=True)

        if not student:
            ctk.CTkLabel(scroll, text="No linked student profile found.", text_color=COLORS["text_muted"]).pack(pady=30)
            return

        rows = db.get_student_attendance_history(student["id"])
        if not rows:
            ctk.CTkLabel(scroll, text="No attendance records yet.", text_color=COLORS["text_muted"]).pack(pady=30)
            return

        for r in rows:
            row = ctk.CTkFrame(scroll, fg_color=COLORS["bg_main"], corner_radius=8)
            row.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(row, text=r["date"], font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["text_dark"]).pack(side="left", padx=14, pady=12)
            color = COLORS["success"] if r["status"] == "Present" else COLORS["danger"]
            ctk.CTkLabel(row, text=r["status"], font=ctk.CTkFont(size=12, weight="bold"), text_color=color).pack(side="right", padx=14)

    def render_my_fees_page(self):
        student = self._get_logged_in_student()
        ctk.CTkLabel(
            self.content_area, text="My Fee Details",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        card = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        card.pack(fill="x", pady=8)

        if not student:
            ctk.CTkLabel(card, text="No linked student profile found.", text_color=COLORS["text_muted"]).pack(pady=30)
            return

        rows = db.get_fees(student_id=student["id"])
        if not rows:
            ctk.CTkLabel(card, text="No fee record assigned yet.", text_color=COLORS["text_muted"]).pack(pady=30)
            return

        f_rec = rows[0]
        status_colors = {"Paid": COLORS["success"], "Partial": COLORS["warning"], "Pending": COLORS["danger"]}
        for k, v in [
            ("Total Fee", f"₹{f_rec['total_amount']:,.0f}"),
            ("Paid Amount", f"₹{f_rec['paid_amount']:,.0f}"),
            ("Pending Balance", f"₹{f_rec['pending_amount']:,.0f}"),
            ("Due Date", f_rec["due_date"]),
            ("Status", f_rec["status"]),
        ]:
            r = ctk.CTkFrame(card, fg_color="transparent")
            r.pack(fill="x", padx=24, pady=8)
            ctk.CTkLabel(r, text=f"{k}:", font=ctk.CTkFont(size=13, weight="bold"), text_color=COLORS["text_muted"]).pack(side="left")
            color = status_colors.get(v, COLORS["text_dark"]) if k == "Status" else COLORS["text_dark"]
            ctk.CTkLabel(r, text=v, font=ctk.CTkFont(size=13, weight="bold" if k == "Status" else "normal"), text_color=color).pack(side="right")

    def export_students_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        students = db.get_students()
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Roll No", "Name", "Email", "Phone", "Department", "Year", "Address", "Registered Date"])
            for s in students:
                writer.writerow([s["roll_no"], s["name"], s["email"], s["phone"],
                                 s["department"], s["year"], s["address"], s["created_at"]])
        db.log_activity("Exported student report to CSV.")
        messagebox.showinfo("Export Complete", f"Report saved successfully to:\n{path}")

    # =========================================================
    # PAGE 7: SETTINGS
    # =========================================================
    def render_settings_page(self):
        ctk.CTkLabel(
            self.content_area, text="Admin Profile Settings",
            font=ctk.CTkFont(size=20, weight="bold"), text_color=COLORS["text_dark"]
        ).pack(anchor="w", pady=(0, 12))

        card = ctk.CTkFrame(self.content_area, fg_color=COLORS["card"], corner_radius=14)
        card.pack(fill="x", pady=8)

        ctk.CTkLabel(card, text="Full Name", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=COLORS["text_muted"]).pack(anchor="w", padx=24, pady=(20, 4))
        self.set_name = ctk.CTkEntry(card, width=320, height=38, corner_radius=8)
        self.set_name.pack(anchor="w", padx=24)
        self.set_name.insert(0, self.admin["full_name"])

        ctk.CTkLabel(card, text="New Password (leave blank to keep current)",
                     font=ctk.CTkFont(size=12, weight="bold"), text_color=COLORS["text_muted"]).pack(anchor="w", padx=24, pady=(14, 4))
        self.set_pwd = ctk.CTkEntry(card, width=320, height=38, corner_radius=8, show="•")
        self.set_pwd.pack(anchor="w", padx=24)

        ctk.CTkButton(
            card, text="Save Changes", height=40, corner_radius=10,
            fg_color=COLORS["purple"], hover_color=COLORS["purple_hover"],
            command=self.save_settings
        ).pack(anchor="w", padx=24, pady=22)

    def save_settings(self):
        new_name = self.set_name.get().strip()
        new_pwd = self.set_pwd.get().strip() or None
        if not new_name:
            messagebox.showerror("Error", "Name cannot be empty.")
            return
        db.update_admin_profile(self.admin["username"], new_name, new_pwd)
        self.admin["full_name"] = new_name
        self.welcome_label.configure(text=f"Welcome back, {new_name} 👋")
        messagebox.showinfo("Updated", "Admin settings saved successfully!")

    # ---------------- LOGOUT ----------------
    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to log out?"):
            self.logged_out = True
            self.destroy()


def launch_app():
    db.init_db()
    while True:
        session = {"admin": None}

        def start_main(admin_data):
            session["admin"] = admin_data

        login = LoginWindow(on_login_success=start_main)
        login.mainloop()

        if not session["admin"]:
            break

        app = CollegeERPApp(session["admin"])
        app.logged_out = False
        app.mainloop()

        if not app.logged_out:
            break


if __name__ == "__main__":
    launch_app()