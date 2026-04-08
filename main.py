"""
JobTrackr v1.0
Dual-mode job application tracker for job seekers and recruiters.
Dark theme · CustomTkinter · SQLite
"""

import tkinter as tk
import tkinter.filedialog as filedialog
import tkinter.messagebox as messagebox
import threading
from datetime import date, datetime
from pathlib import Path

import customtkinter as ctk

from database import (
    DB, SEEKER_STATUSES, RECRUITER_STAGES, STATUS_COLORS
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── Palette ────────────────────────────────────────────────────────────────────
BG_BASE      = "#0F1117"
BG_SURFACE   = "#1A1D27"
BG_SURFACE2  = "#222636"
BG_SIDEBAR   = "#0D0F18"
BORDER       = "#2D3748"
ACCENT       = "#6C63FF"
ACCENT_HOVER = "#5A52E0"
ACCENT_LIGHT = "#2D2B4E"
TEXT_PRIMARY = "#F1F5F9"
TEXT_SEC     = "#94A3B8"
TEXT_MUTED   = "#475569"
GREEN        = "#10B981"
GREEN_LIGHT  = "#0D2B1F"
ORANGE       = "#F59E0B"
ORANGE_LIGHT = "#2D2010"
RED          = "#EF4444"
RED_LIGHT    = "#2D1515"
CYAN         = "#00D4FF"
PINK         = "#EC4899"

PRIORITY_LABELS = {1: ("Low", TEXT_MUTED), 2: ("Medium", ORANGE), 3: ("High", RED)}
PRIORITY_STARS  = {1: "★☆☆", 2: "★★☆", 3: "★★★"}

INTERVIEW_TYPES = ["Phone", "Video", "On-site", "Technical", "Behavioral", "Panel", "Take-home"]
SOURCES         = ["LinkedIn", "Indeed", "Company Website", "Referral", "Glassdoor", "Recruiter",
                   "Handshake", "AngelList", "ZipRecruiter", "Other"]


# ── Helpers ────────────────────────────────────────────────────────────────────

def status_badge_color(status: str) -> str:
    return STATUS_COLORS.get(status, ACCENT)

def fmt_date(d: str | None) -> str:
    if not d:
        return "—"
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%b %d, %Y")
    except Exception:
        return d

def days_ago(d: str | None) -> str:
    if not d:
        return ""
    try:
        delta = (date.today() - datetime.strptime(d, "%Y-%m-%d").date()).days
        if delta == 0: return "Today"
        if delta == 1: return "Yesterday"
        return f"{delta}d ago"
    except Exception:
        return ""

def salary_fmt(lo, hi) -> str:
    if lo and hi:
        return f"${lo:,.0f} – ${hi:,.0f}"
    if lo:
        return f"${lo:,.0f}+"
    return "—"


# ── Reusable widgets ───────────────────────────────────────────────────────────

def labeled_entry(parent, label: str, row: int, col: int = 0,
                  placeholder: str = "", width: int = 200,
                  colspan: int = 1) -> ctk.CTkEntry:
    ctk.CTkLabel(parent, text=label, font=ctk.CTkFont("Segoe UI", 11),
                 text_color=TEXT_SEC, fg_color="transparent"
                 ).grid(row=row, column=col, columnspan=colspan,
                        sticky="w", padx=(12, 4), pady=(8, 0))
    e = ctk.CTkEntry(parent, width=width, height=34,
                     fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
                     border_color=BORDER, corner_radius=8,
                     placeholder_text=placeholder)
    e.grid(row=row + 1, column=col, columnspan=colspan,
           sticky="ew", padx=(12, 4), pady=(0, 2))
    return e

def section_header(parent, text: str, pady=(16, 6)):
    f = ctk.CTkFrame(parent, fg_color=ACCENT_LIGHT, corner_radius=6, height=28)
    f.pack(fill="x", padx=12, pady=pady)
    f.pack_propagate(False)
    ctk.CTkLabel(f, text=text, font=ctk.CTkFont("Segoe UI", 11, "bold"),
                 text_color=ACCENT, fg_color=ACCENT_LIGHT).pack(side="left", padx=10)


# ── Status badge label ─────────────────────────────────────────────────────────

class StatusBadge(ctk.CTkLabel):
    def __init__(self, parent, status: str, **kwargs):
        color = status_badge_color(status)
        super().__init__(parent, text=f"  {status}  ",
                         font=ctk.CTkFont("Segoe UI", 10, "bold"),
                         text_color=color, fg_color=BG_SURFACE2,
                         corner_radius=6, **kwargs)


# ── Add/Edit Application Dialog ────────────────────────────────────────────────

class AppDialog(ctk.CTkToplevel):
    def __init__(self, parent, mode: str = "seeker", app: dict | None = None):
        super().__init__(parent)
        self.title(("Edit" if app else "Add") + (" Job" if mode == "seeker" else " Role"))
        self.geometry("640x720")
        self.resizable(True, True)
        self.configure(fg_color=BG_SURFACE)
        self.grab_set()
        self.result: dict | None = None
        self._mode = mode
        self._build(app)

    def _build(self, app: dict | None):
        statuses = SEEKER_STATUSES if self._mode == "seeker" else RECRUITER_STAGES

        scroll = ctk.CTkScrollableFrame(self, fg_color=BG_SURFACE,
                                         scrollbar_button_color=BORDER,
                                         scrollbar_button_hover_color=ACCENT)
        scroll.pack(fill="both", expand=True)
        scroll.columnconfigure((0, 1), weight=1)

        # ── Core fields
        section_header(scroll, "📋 Position Details")

        self._company = labeled_entry(scroll, "Company *", 1, 0, "e.g. Google")
        self._role    = labeled_entry(scroll, "Job Title *", 1, 1, "e.g. Sr. Support Engineer")

        self._status_var = ctk.StringVar(value=app["status"] if app else statuses[1])
        ctk.CTkLabel(scroll, text="Status", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=3, column=0, sticky="w", padx=(12, 4), pady=(8, 0))
        ctk.CTkOptionMenu(scroll, values=statuses, variable=self._status_var,
                          fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
                          button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                          dropdown_fg_color=BG_SURFACE2, dropdown_text_color=TEXT_PRIMARY,
                          corner_radius=8, height=34
                          ).grid(row=4, column=0, sticky="ew", padx=(12, 4), pady=(0, 2))

        self._priority_var = ctk.StringVar(value=str(app["priority"] if app else 2))
        ctk.CTkLabel(scroll, text="Priority", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=3, column=1, sticky="w", padx=(12, 4), pady=(8, 0))
        ctk.CTkOptionMenu(scroll, values=["1 — Low", "2 — Medium", "3 — High"],
                          fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
                          button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                          dropdown_fg_color=BG_SURFACE2, dropdown_text_color=TEXT_PRIMARY,
                          corner_radius=8, height=34,
                          command=lambda v: self._priority_var.set(v[0])
                          ).grid(row=4, column=1, sticky="ew", padx=(12, 4), pady=(0, 2))

        self._location = labeled_entry(scroll, "Location", 5, 0, "City, State or Remote")
        self._source   = labeled_entry(scroll, "Source", 5, 1, "LinkedIn, Referral…")
        self._job_url  = labeled_entry(scroll, "Job URL", 7, 0, "https://…", colspan=2)

        self._remote_var = ctk.BooleanVar(value=bool(app.get("remote", 0)) if app else False)
        ctk.CTkCheckBox(scroll, text="Remote / Hybrid",
                        variable=self._remote_var,
                        fg_color=ACCENT, hover_color=ACCENT_HOVER,
                        text_color=TEXT_PRIMARY,
                        font=ctk.CTkFont("Segoe UI", 12)
                        ).grid(row=9, column=0, sticky="w", padx=12, pady=(8, 4))

        # ── Salary
        section_header(scroll, "💰 Compensation")
        self._sal_min = labeled_entry(scroll, "Salary Min ($)", 11, 0, "60000")
        self._sal_max = labeled_entry(scroll, "Salary Max ($)", 11, 1, "90000")

        # ── Contact
        section_header(scroll, "👤 Contact")
        self._contact_name  = labeled_entry(scroll, "Contact Name",  13, 0, "Hiring Manager")
        self._contact_email = labeled_entry(scroll, "Contact Email", 13, 1, "hr@company.com")
        self._contact_phone = labeled_entry(scroll, "Contact Phone", 15, 0, "+1 (555) 000-0000")
        self._resume_ver    = labeled_entry(scroll, "Resume Version", 15, 1, "v3_tailored")

        # ── Dates
        section_header(scroll, "📅 Dates")
        self._date_applied   = labeled_entry(scroll, "Date Applied",   17, 0, "YYYY-MM-DD")
        self._follow_up_date = labeled_entry(scroll, "Follow-up Date", 17, 1, "YYYY-MM-DD")

        # ── Notes
        section_header(scroll, "📝 Notes & Resume Match")
        ctk.CTkLabel(scroll, text="Notes / Resume Match",
                     font=ctk.CTkFont("Segoe UI", 11), text_color=TEXT_SEC,
                     fg_color="transparent").grid(row=20, column=0, columnspan=2,
                                                   sticky="w", padx=12, pady=(4, 0))
        self._notes = ctk.CTkTextbox(scroll, height=100, fg_color=BG_SURFACE2,
                                      text_color=TEXT_PRIMARY, border_color=BORDER,
                                      border_width=1, corner_radius=8,
                                      font=ctk.CTkFont("Segoe UI", 12))
        self._notes.grid(row=21, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 4))

        # Populate
        if app:
            def _set(entry, val):
                if val:
                    entry.delete(0, "end")
                    entry.insert(0, str(val))

            _set(self._company,      app.get("company"))
            _set(self._role,         app.get("role"))
            _set(self._location,     app.get("location"))
            _set(self._source,       app.get("source"))
            _set(self._job_url,      app.get("job_url"))
            _set(self._sal_min,      app.get("salary_min"))
            _set(self._sal_max,      app.get("salary_max"))
            _set(self._contact_name,  app.get("contact_name"))
            _set(self._contact_email, app.get("contact_email"))
            _set(self._contact_phone, app.get("contact_phone"))
            _set(self._resume_ver,    app.get("resume_version"))
            _set(self._date_applied,  app.get("date_applied"))
            _set(self._follow_up_date, app.get("follow_up_date"))
            if app.get("notes"):
                self._notes.insert("1.0", app["notes"])

        # Save button
        btn_row = ctk.CTkFrame(self, fg_color=BG_SURFACE)
        btn_row.pack(fill="x", padx=16, pady=12)
        ctk.CTkButton(btn_row, text="💾 Save",
                      fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      text_color=TEXT_PRIMARY, corner_radius=8, height=38,
                      font=ctk.CTkFont("Segoe UI", 13, "bold"),
                      command=self._save).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_row, text="Cancel",
                      fg_color=BG_SURFACE2, hover_color=BORDER,
                      text_color=TEXT_SEC, corner_radius=8, height=38,
                      command=self.destroy).pack(side="left")

    def _save(self):
        company = self._company.get().strip()
        role    = self._role.get().strip()
        if not company or not role:
            messagebox.showerror("Required", "Company and Job Title are required.", parent=self)
            return

        def _float(e):
            v = e.get().strip().replace("$", "").replace(",", "")
            return float(v) if v else None

        priority_raw = self._priority_var.get()
        try:
            priority = int(priority_raw[0])
        except Exception:
            priority = 2

        self.result = {
            "mode":           self._mode,
            "company":        company,
            "role":           role,
            "status":         self._status_var.get(),
            "priority":       priority,
            "location":       self._location.get().strip() or None,
            "source":         self._source.get().strip() or None,
            "job_url":        self._job_url.get().strip() or None,
            "remote":         int(self._remote_var.get()),
            "salary_min":     _float(self._sal_min),
            "salary_max":     _float(self._sal_max),
            "contact_name":   self._contact_name.get().strip() or None,
            "contact_email":  self._contact_email.get().strip() or None,
            "contact_phone":  self._contact_phone.get().strip() or None,
            "resume_version": self._resume_ver.get().strip() or None,
            "date_applied":   self._date_applied.get().strip() or date.today().isoformat(),
            "follow_up_date": self._follow_up_date.get().strip() or None,
            "notes":          self._notes.get("1.0", "end").strip() or None,
        }
        self.destroy()


# ── Interview Dialog ───────────────────────────────────────────────────────────

class InterviewDialog(ctk.CTkToplevel):
    def __init__(self, parent, app_id: int, interview: dict | None = None):
        super().__init__(parent)
        self.title("Edit Interview" if interview else "Log Interview Round")
        self.geometry("460x420")
        self.resizable(False, False)
        self.configure(fg_color=BG_SURFACE)
        self.grab_set()
        self.result: dict | None = None
        self._app_id = app_id
        self._build(interview)

    def _build(self, iv: dict | None):
        f = ctk.CTkFrame(self, fg_color=BG_SURFACE)
        f.pack(fill="both", expand=True, padx=20, pady=16)
        f.columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(f, text="Round Name *", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=0, column=0, sticky="w", pady=(0, 2))
        self._round = ctk.CTkEntry(f, height=34, fg_color=BG_SURFACE2,
                                    text_color=TEXT_PRIMARY, border_color=BORDER,
                                    corner_radius=8, placeholder_text="e.g. Round 1 Technical")
        self._round.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(f, text="Date", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=2, column=0, sticky="w", pady=(0, 2))
        self._date = ctk.CTkEntry(f, height=34, fg_color=BG_SURFACE2,
                                   text_color=TEXT_PRIMARY, border_color=BORDER,
                                   corner_radius=8, placeholder_text="YYYY-MM-DD")
        self._date.grid(row=3, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))

        ctk.CTkLabel(f, text="Type", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=2, column=1, sticky="w", pady=(0, 2))
        self._type_var = ctk.StringVar(value="Video")
        ctk.CTkOptionMenu(f, values=INTERVIEW_TYPES, variable=self._type_var,
                          fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
                          button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                          dropdown_fg_color=BG_SURFACE2, dropdown_text_color=TEXT_PRIMARY,
                          corner_radius=8, height=34
                          ).grid(row=3, column=1, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(f, text="Interviewers", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=4, column=0, sticky="w", pady=(0, 2))
        self._interviewers = ctk.CTkEntry(f, height=34, fg_color=BG_SURFACE2,
                                           text_color=TEXT_PRIMARY, border_color=BORDER,
                                           corner_radius=8, placeholder_text="Jane Doe, John Smith")
        self._interviewers.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(f, text="Outcome", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=6, column=0, sticky="w", pady=(0, 2))
        self._outcome_var = ctk.StringVar(value="Pending")
        ctk.CTkOptionMenu(f, values=["Pending", "Passed", "Failed", "Awaiting decision"],
                          variable=self._outcome_var,
                          fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
                          button_color=ACCENT, button_hover_color=ACCENT_HOVER,
                          dropdown_fg_color=BG_SURFACE2, dropdown_text_color=TEXT_PRIMARY,
                          corner_radius=8, height=34
                          ).grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        ctk.CTkLabel(f, text="Notes", font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_SEC, fg_color="transparent"
                     ).grid(row=8, column=0, sticky="w", pady=(0, 2))
        self._notes = ctk.CTkTextbox(f, height=80, fg_color=BG_SURFACE2,
                                      text_color=TEXT_PRIMARY, border_color=BORDER,
                                      border_width=1, corner_radius=8,
                                      font=ctk.CTkFont("Segoe UI", 12))
        self._notes.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        if iv:
            def _s(e, v):
                if v:
                    e.delete(0, "end"); e.insert(0, v)
            _s(self._round, iv.get("round_name"))
            _s(self._date,  iv.get("interview_date"))
            _s(self._interviewers, iv.get("interviewers"))
            if iv.get("interview_type"):
                self._type_var.set(iv["interview_type"])
            if iv.get("outcome"):
                self._outcome_var.set(iv["outcome"])
            if iv.get("notes"):
                self._notes.insert("1.0", iv["notes"])

        btn_row = ctk.CTkFrame(f, fg_color=BG_SURFACE)
        btn_row.grid(row=10, column=0, columnspan=2, sticky="w")
        ctk.CTkButton(btn_row, text="Save", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      text_color=TEXT_PRIMARY, corner_radius=8, height=34,
                      command=self._save).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_row, text="Cancel", fg_color=BG_SURFACE2, hover_color=BORDER,
                      text_color=TEXT_SEC, corner_radius=8, height=34,
                      command=self.destroy).pack(side="left")

    def _save(self):
        if not self._round.get().strip():
            messagebox.showerror("Required", "Round name is required.", parent=self)
            return
        self.result = {
            "app_id":         self._app_id,
            "round_name":     self._round.get().strip(),
            "interview_date": self._date.get().strip() or None,
            "interview_type": self._type_var.get(),
            "interviewers":   self._interviewers.get().strip() or None,
            "outcome":        self._outcome_var.get(),
            "notes":          self._notes.get("1.0", "end").strip() or None,
        }
        self.destroy()


# ── Detail Panel (right side) ─────────────────────────────────────────────────

class DetailPanel(ctk.CTkFrame):
    def __init__(self, parent, db: DB, mode: str, on_update, **kwargs):
        super().__init__(parent, fg_color=BG_SURFACE, corner_radius=12,
                         border_width=1, border_color=BORDER, **kwargs)
        self.db        = db
        self.mode      = mode
        self.on_update = on_update
        self._app: dict | None = None
        self._build_empty()

    def _build_empty(self):
        for w in self.winfo_children():
            w.destroy()
        ctk.CTkLabel(self, text="Select an application\nto view details",
                     font=ctk.CTkFont("Segoe UI", 13),
                     text_color=TEXT_MUTED, fg_color=BG_SURFACE,
                     justify="center").pack(expand=True, pady=60)

    def load(self, app: dict):
        self._app = app
        for w in self.winfo_children():
            w.destroy()

        scroll = ctk.CTkScrollableFrame(self, fg_color=BG_SURFACE,
                                         scrollbar_button_color=BORDER,
                                         scrollbar_button_hover_color=ACCENT)
        scroll.pack(fill="both", expand=True)
        scroll.columnconfigure(0, weight=1)

        # ── Header
        hdr = ctk.CTkFrame(scroll, fg_color=ACCENT_LIGHT, corner_radius=10)
        hdr.pack(fill="x", padx=12, pady=(12, 6))
        top = ctk.CTkFrame(hdr, fg_color=ACCENT_LIGHT)
        top.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(top, text=app["company"],
                     font=ctk.CTkFont("Segoe UI", 18, "bold"),
                     text_color=TEXT_PRIMARY, fg_color=ACCENT_LIGHT).pack(side="left")
        if app.get("remote"):
            ctk.CTkLabel(top, text="  🌐 Remote",
                         font=ctk.CTkFont("Segoe UI", 10),
                         text_color=CYAN, fg_color=ACCENT_LIGHT).pack(side="left")

        ctk.CTkLabel(hdr, text=app["role"],
                     font=ctk.CTkFont("Segoe UI", 14),
                     text_color=TEXT_SEC, fg_color=ACCENT_LIGHT).pack(anchor="w", padx=14)

        badge_row = ctk.CTkFrame(hdr, fg_color=ACCENT_LIGHT)
        badge_row.pack(fill="x", padx=14, pady=(6, 12))
        sc = status_badge_color(app["status"])
        ctk.CTkLabel(badge_row, text=f"● {app['status']}",
                     font=ctk.CTkFont("Segoe UI", 11, "bold"),
                     text_color=sc, fg_color=ACCENT_LIGHT).pack(side="left")
        pl, pc = PRIORITY_LABELS.get(app["priority"], ("Medium", ORANGE))
        ctk.CTkLabel(badge_row, text=f"  {PRIORITY_STARS.get(app['priority'], '★★☆')} {pl}",
                     font=ctk.CTkFont("Segoe UI", 11),
                     text_color=pc, fg_color=ACCENT_LIGHT).pack(side="left", padx=12)

        # Action buttons
        act = ctk.CTkFrame(scroll, fg_color=BG_SURFACE)
        act.pack(fill="x", padx=12, pady=(4, 8))
        ctk.CTkButton(act, text="✏ Edit", width=80, height=30, corner_radius=8,
                      fg_color=ACCENT_LIGHT, hover_color=ACCENT,
                      text_color=TEXT_PRIMARY,
                      command=self._edit).pack(side="left", padx=(0, 6))
        ctk.CTkButton(act, text="🗓 Interview", width=100, height=30, corner_radius=8,
                      fg_color=BG_SURFACE2, hover_color=BORDER,
                      text_color=TEXT_SEC, border_width=1, border_color=BORDER,
                      command=self._add_interview).pack(side="left", padx=(0, 6))
        ctk.CTkButton(act, text="⏰ Reminder", width=100, height=30, corner_radius=8,
                      fg_color=BG_SURFACE2, hover_color=BORDER,
                      text_color=TEXT_SEC, border_width=1, border_color=BORDER,
                      command=self._add_reminder).pack(side="left", padx=(0, 6))
        if app.get("job_url"):
            import webbrowser
            ctk.CTkButton(act, text="🔗 Open JD", width=90, height=30, corner_radius=8,
                          fg_color=BG_SURFACE2, hover_color=BORDER,
                          text_color=CYAN, border_width=1, border_color=BORDER,
                          command=lambda: webbrowser.open(app["job_url"])
                          ).pack(side="left", padx=(0, 6))

        def _info_row(label, value, color=TEXT_SEC):
            if not value or value == "—":
                return
            row = ctk.CTkFrame(scroll, fg_color=BG_SURFACE)
            row.pack(fill="x", padx=16, pady=2)
            ctk.CTkLabel(row, text=f"{label}:", width=120,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE, anchor="w").pack(side="left")
            ctk.CTkLabel(row, text=str(value),
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=color, fg_color=BG_SURFACE,
                         wraplength=220, justify="left").pack(side="left", padx=4)

        # ── Details
        section_header(scroll, "📋 Details", pady=(8, 4))
        _info_row("Location",   app.get("location") or "—")
        _info_row("Salary",     salary_fmt(app.get("salary_min"), app.get("salary_max")), GREEN)
        _info_row("Source",     app.get("source") or "—")
        _info_row("Applied",    fmt_date(app.get("date_applied")))
        _info_row("Updated",    fmt_date(app.get("date_updated")))
        _info_row("Follow-up",  fmt_date(app.get("follow_up_date")), ORANGE)
        _info_row("Resume Ver", app.get("resume_version") or "—")

        if any([app.get("contact_name"), app.get("contact_email")]):
            section_header(scroll, "👤 Contact", pady=(8, 4))
            _info_row("Name",  app.get("contact_name") or "—")
            _info_row("Email", app.get("contact_email") or "—", CYAN)
            _info_row("Phone", app.get("contact_phone") or "—")

        if app.get("notes"):
            section_header(scroll, "📝 Notes", pady=(8, 4))
            ctk.CTkLabel(scroll, text=app["notes"],
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_SEC, fg_color=BG_SURFACE,
                         wraplength=280, justify="left").pack(anchor="w", padx=16, pady=(0, 8))

        # ── Interview rounds
        interviews = self.db.get_interviews(app["id"])
        section_header(scroll, f"🎙 Interview Rounds ({len(interviews)})", pady=(8, 4))
        if interviews:
            for iv in interviews:
                icard = ctk.CTkFrame(scroll, fg_color=BG_SURFACE2, corner_radius=8,
                                      border_width=1, border_color=BORDER)
                icard.pack(fill="x", padx=12, pady=3)
                top_row = ctk.CTkFrame(icard, fg_color=BG_SURFACE2)
                top_row.pack(fill="x", padx=10, pady=(8, 2))
                ctk.CTkLabel(top_row, text=iv["round_name"],
                             font=ctk.CTkFont("Segoe UI", 12, "bold"),
                             text_color=TEXT_PRIMARY, fg_color=BG_SURFACE2).pack(side="left")
                outcome_color = {"Passed": GREEN, "Failed": RED, "Pending": ORANGE}.get(
                    iv.get("outcome", "Pending"), TEXT_MUTED)
                ctk.CTkLabel(top_row, text=iv.get("outcome", ""),
                             font=ctk.CTkFont("Segoe UI", 10),
                             text_color=outcome_color, fg_color=BG_SURFACE2).pack(side="right")
                details = ctk.CTkFrame(icard, fg_color=BG_SURFACE2)
                details.pack(fill="x", padx=10, pady=(0, 6))
                meta = " · ".join(filter(None, [
                    fmt_date(iv.get("interview_date")),
                    iv.get("interview_type"),
                    iv.get("interviewers"),
                ]))
                ctk.CTkLabel(details, text=meta,
                             font=ctk.CTkFont("Segoe UI", 10),
                             text_color=TEXT_MUTED, fg_color=BG_SURFACE2).pack(side="left")
                ctk.CTkButton(details, text="🗑", width=26, height=22, corner_radius=4,
                              fg_color=RED_LIGHT, hover_color=RED, text_color=RED,
                              command=lambda i=iv["id"]: self._del_interview(i)
                              ).pack(side="right")
        else:
            ctk.CTkLabel(scroll, text="No interview rounds logged yet.",
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE).pack(anchor="w", padx=16, pady=4)

    def _edit(self):
        if not self._app:
            return
        dlg = AppDialog(self, mode=self.mode, app=self._app)
        self.wait_window(dlg)
        if dlg.result:
            self.db.update_application(self._app["id"], dlg.result)
            updated = self.db.get_application(self._app["id"])
            self.load(updated)
            self.on_update()

    def _add_interview(self):
        if not self._app:
            return
        dlg = InterviewDialog(self, self._app["id"])
        self.wait_window(dlg)
        if dlg.result:
            self.db.add_interview(dlg.result)
            updated = self.db.get_application(self._app["id"])
            self.load(updated)

    def _del_interview(self, iid: int):
        if messagebox.askyesno("Delete", "Remove this interview round?", parent=self):
            self.db.delete_interview(iid)
            updated = self.db.get_application(self._app["id"])
            self.load(updated)

    def _add_reminder(self):
        if not self._app:
            return
        title = tk.simpledialog.askstring("Reminder", "Reminder title:", parent=self)
        if not title:
            return
        due = tk.simpledialog.askstring("Due Date", "Due date (YYYY-MM-DD):", parent=self)
        if not due:
            return
        self.db.add_reminder("app", self._app["id"], title, due)
        messagebox.showinfo("Saved", f"Reminder set for {due}", parent=self)


# ── Kanban Board ───────────────────────────────────────────────────────────────

class KanbanBoard(ctk.CTkFrame):
    def __init__(self, parent, db: DB, mode: str, on_select, **kwargs):
        super().__init__(parent, fg_color=BG_BASE, **kwargs)
        self.db        = db
        self.mode      = mode
        self.on_select = on_select
        self._cards: dict[int, ctk.CTkFrame] = {}
        self.columnconfigure(tuple(range(7)), weight=1)

    def refresh(self, apps: list[dict]):
        for w in self.winfo_children():
            w.destroy()
        self._cards = {}

        statuses = SEEKER_STATUSES if self.mode == "seeker" else RECRUITER_STAGES
        by_status: dict[str, list] = {s: [] for s in statuses}
        for app in apps:
            by_status.setdefault(app["status"], []).append(app)

        for col_idx, status in enumerate(statuses):
            col_apps = by_status.get(status, [])
            color    = status_badge_color(status)

            col_frame = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=10,
                                      border_width=1, border_color=BORDER)
            col_frame.grid(row=0, column=col_idx, sticky="nsew", padx=4, pady=4)
            col_frame.rowconfigure(1, weight=1)
            col_frame.columnconfigure(0, weight=1)
            self.rowconfigure(0, weight=1)

            # Column header
            hdr = ctk.CTkFrame(col_frame, fg_color=BG_SURFACE2, corner_radius=8,
                               height=36)
            hdr.grid(row=0, column=0, sticky="ew", padx=6, pady=(8, 4))
            hdr.pack_propagate(False)
            ctk.CTkLabel(hdr, text=f"● {status}",
                         font=ctk.CTkFont("Segoe UI", 11, "bold"),
                         text_color=color, fg_color=BG_SURFACE2).pack(side="left", padx=8)
            ctk.CTkLabel(hdr, text=str(len(col_apps)),
                         font=ctk.CTkFont("Segoe UI", 11, "bold"),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE2).pack(side="right", padx=8)

            # Card scroll
            cards_scroll = ctk.CTkScrollableFrame(col_frame, fg_color=BG_SURFACE,
                                                   corner_radius=0,
                                                   scrollbar_button_color=BORDER,
                                                   scrollbar_button_hover_color=ACCENT)
            cards_scroll.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 6))

            for app in col_apps:
                self._make_card(cards_scroll, app, color)

    def _make_card(self, parent, app: dict, color: str):
        card = ctk.CTkFrame(parent, fg_color=BG_SURFACE2, corner_radius=8,
                            border_width=1, border_color=BORDER, cursor="hand2")
        card.pack(fill="x", pady=3, padx=2)
        card.bind("<Button-1>", lambda e, a=app: self.on_select(a))
        for child in card.winfo_children():
            child.bind("<Button-1>", lambda e, a=app: self.on_select(a))

        def _enter(e, c=card): c.configure(border_color=color)
        def _leave(e, c=card): c.configure(border_color=BORDER)
        card.bind("<Enter>", _enter)
        card.bind("<Leave>", _leave)

        top = ctk.CTkFrame(card, fg_color=BG_SURFACE2)
        top.pack(fill="x", padx=10, pady=(8, 2))
        top.bind("<Button-1>", lambda e, a=app: self.on_select(a))

        ctk.CTkLabel(top, text=app["company"],
                     font=ctk.CTkFont("Segoe UI", 12, "bold"),
                     text_color=TEXT_PRIMARY, fg_color=BG_SURFACE2,
                     anchor="w").pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(top, text=PRIORITY_STARS.get(app["priority"], ""),
                     font=ctk.CTkFont("Segoe UI", 9),
                     text_color=ORANGE, fg_color=BG_SURFACE2).pack(side="right")

        ctk.CTkLabel(card, text=app["role"],
                     font=ctk.CTkFont("Segoe UI", 10),
                     text_color=TEXT_SEC, fg_color=BG_SURFACE2,
                     anchor="w").pack(fill="x", padx=10)

        bottom = ctk.CTkFrame(card, fg_color=BG_SURFACE2)
        bottom.pack(fill="x", padx=10, pady=(4, 8))
        bottom.bind("<Button-1>", lambda e, a=app: self.on_select(a))

        if app.get("location"):
            ctk.CTkLabel(bottom, text=f"📍 {app['location'][:18]}",
                         font=ctk.CTkFont("Segoe UI", 9),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE2).pack(side="left")
        if app.get("date_applied"):
            ctk.CTkLabel(bottom, text=days_ago(app["date_applied"]),
                         font=ctk.CTkFont("Segoe UI", 9),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE2).pack(side="right")

        salary = salary_fmt(app.get("salary_min"), app.get("salary_max"))
        if salary != "—":
            ctk.CTkLabel(card, text=f"💰 {salary}",
                         font=ctk.CTkFont("Segoe UI", 9),
                         text_color=GREEN, fg_color=BG_SURFACE2).pack(anchor="w", padx=10, pady=(0, 6))


# ── Analytics View ─────────────────────────────────────────────────────────────

class AnalyticsView(ctk.CTkScrollableFrame):
    def __init__(self, parent, db: DB, mode: str, **kwargs):
        super().__init__(parent, fg_color=BG_BASE,
                         scrollbar_button_color=BORDER,
                         scrollbar_button_hover_color=ACCENT, **kwargs)
        self.db   = db
        self.mode = mode
        self.columnconfigure((0, 1, 2), weight=1)

    def refresh(self):
        for w in self.winfo_children():
            w.destroy()
        if self.mode == "seeker":
            self._build_seeker()
        else:
            self._build_recruiter()

    def _stat_card(self, parent, row, col, value, label, color=ACCENT, sub=""):
        card = ctk.CTkFrame(parent, fg_color=BG_SURFACE, corner_radius=12,
                            border_width=1, border_color=BORDER)
        card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
        ctk.CTkLabel(card, text=str(value),
                     font=ctk.CTkFont("Segoe UI", 36, "bold"),
                     text_color=color, fg_color=BG_SURFACE).pack(pady=(16, 0))
        ctk.CTkLabel(card, text=label,
                     font=ctk.CTkFont("Segoe UI", 12),
                     text_color=TEXT_SEC, fg_color=BG_SURFACE).pack()
        if sub:
            ctk.CTkLabel(card, text=sub,
                         font=ctk.CTkFont("Segoe UI", 10),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE).pack(pady=(0, 14))
        else:
            ctk.CTkFrame(card, height=14, fg_color=BG_SURFACE).pack()

    def _build_seeker(self):
        data = self.db.get_seeker_analytics()

        # Stat cards row
        stats_frame = ctk.CTkFrame(self, fg_color=BG_BASE)
        stats_frame.pack(fill="x", padx=8, pady=(8, 0))
        stats_frame.columnconfigure((0, 1, 2, 3), weight=1)
        self._stat_card(stats_frame, 0, 0, data["total"],           "Total Applications", ACCENT)
        self._stat_card(stats_frame, 0, 1, f"{data['response_rate']}%", "Response Rate",  CYAN)
        self._stat_card(stats_frame, 0, 2, f"{data['interview_rate']}%","Interview Rate",  ORANGE)
        self._stat_card(stats_frame, 0, 3, f"{data['offer_rate']}%",    "Offer Rate",     GREEN)

        # Status breakdown bar
        if data["by_status"]:
            self._section("📊 Applications by Status")
            self._horiz_bars(data["by_status"], data["total"])

        # Monthly trend
        if data["by_month"]:
            self._section("📅 Monthly Applications (Last 6 Months)")
            self._month_chart(data["by_month"])

        # Source breakdown
        if data["by_source"]:
            self._section("🔍 Applications by Source")
            self._horiz_bars(
                {r["source"]: r["cnt"] for r in data["by_source"]},
                data["total"], color=CYAN
            )

        # Top companies
        if data["top_companies"]:
            self._section("🏢 Most Applied Companies")
            for r in data["top_companies"]:
                self._label_row(r["company"], r["cnt"], "applications")

    def _build_recruiter(self):
        data = self.db.get_recruiter_analytics()
        stats_frame = ctk.CTkFrame(self, fg_color=BG_BASE)
        stats_frame.pack(fill="x", padx=8, pady=(8, 0))
        stats_frame.columnconfigure((0, 1, 2, 3), weight=1)
        self._stat_card(stats_frame, 0, 0, data["total_roles"],      "Open Roles",        ACCENT)
        self._stat_card(stats_frame, 0, 1, data["total_candidates"], "Total Candidates",  CYAN)
        self._stat_card(stats_frame, 0, 2, data["hired"],            "Hired",             GREEN)
        self._stat_card(stats_frame, 0, 3, f"{data['hire_rate']}%",  "Hire Rate",         ORANGE)

        if data["pipeline"]:
            self._section("📊 Candidate Pipeline")
            self._horiz_bars(data["pipeline"], data["total_candidates"])

        if data["by_source"]:
            self._section("🔍 Candidates by Source")
            self._horiz_bars(
                {r["source"]: r["cnt"] for r in data["by_source"]},
                data["total_candidates"], color=CYAN
            )

    def _section(self, title: str):
        ctk.CTkLabel(self, text=title,
                     font=ctk.CTkFont("Segoe UI", 13, "bold"),
                     text_color=TEXT_PRIMARY, fg_color=BG_BASE
                     ).pack(anchor="w", padx=16, pady=(16, 4))

    def _horiz_bars(self, data: dict, total: int, color: str = ACCENT):
        frame = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=10,
                             border_width=1, border_color=BORDER)
        frame.pack(fill="x", padx=8, pady=(0, 4))
        for label, count in sorted(data.items(), key=lambda x: -x[1]):
            pct = count / total if total else 0
            bar_color = STATUS_COLORS.get(label, color)
            row = ctk.CTkFrame(frame, fg_color=BG_SURFACE)
            row.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(row, text=label, width=130,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_SEC, fg_color=BG_SURFACE, anchor="w").pack(side="left")
            bar_bg = ctk.CTkFrame(row, fg_color=BG_SURFACE2, corner_radius=4, height=16)
            bar_bg.pack(side="left", fill="x", expand=True, padx=(4, 8))
            bar_bg.pack_propagate(False)
            if pct > 0:
                ctk.CTkFrame(bar_bg, fg_color=bar_color, corner_radius=4, height=16
                             ).place(relx=0, rely=0, relwidth=min(pct, 1), relheight=1)
            ctk.CTkLabel(row, text=str(count), width=30,
                         font=ctk.CTkFont("Segoe UI", 11, "bold"),
                         text_color=TEXT_PRIMARY, fg_color=BG_SURFACE).pack(side="right")

    def _month_chart(self, months: list[dict]):
        frame = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=10,
                             border_width=1, border_color=BORDER)
        frame.pack(fill="x", padx=8, pady=(0, 4))
        max_cnt = max(r["cnt"] for r in months) or 1
        for r in reversed(months):
            pct = r["cnt"] / max_cnt
            row = ctk.CTkFrame(frame, fg_color=BG_SURFACE)
            row.pack(fill="x", padx=14, pady=4)
            ctk.CTkLabel(row, text=r["month"], width=80,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_SEC, fg_color=BG_SURFACE).pack(side="left")
            bar_bg = ctk.CTkFrame(row, fg_color=BG_SURFACE2, corner_radius=4, height=16)
            bar_bg.pack(side="left", fill="x", expand=True, padx=(4, 8))
            bar_bg.pack_propagate(False)
            ctk.CTkFrame(bar_bg, fg_color=ACCENT, corner_radius=4, height=16
                         ).place(relx=0, rely=0, relwidth=pct, relheight=1)
            ctk.CTkLabel(row, text=str(r["cnt"]), width=30,
                         font=ctk.CTkFont("Segoe UI", 11, "bold"),
                         text_color=TEXT_PRIMARY, fg_color=BG_SURFACE).pack(side="right")

    def _label_row(self, label: str, count: int, unit: str):
        row = ctk.CTkFrame(self, fg_color=BG_SURFACE2, corner_radius=8)
        row.pack(fill="x", padx=8, pady=2)
        ctk.CTkLabel(row, text=label, font=ctk.CTkFont("Segoe UI", 12),
                     text_color=TEXT_PRIMARY, fg_color=BG_SURFACE2).pack(side="left", padx=12, pady=8)
        ctk.CTkLabel(row, text=f"{count} {unit}",
                     font=ctk.CTkFont("Segoe UI", 11),
                     text_color=TEXT_MUTED, fg_color=BG_SURFACE2).pack(side="right", padx=12)


# ── Main Application ───────────────────────────────────────────────────────────

class JobTrackr(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("JobTrackr — Application & Recruitment Tracker")
        self.geometry("1440x900")
        self.minsize(1100, 700)
        self.configure(fg_color=BG_BASE)

        self.db             = DB()
        self._mode          = "seeker"    # "seeker" or "recruiter"
        self._view          = "kanban"    # "kanban" or "list"
        self._search        = ""
        self._filter_status = "All"
        self._selected_app: dict | None = None

        self._build()
        self._refresh()
        self._check_reminders()

    # ── Build ───────────────────────────────────────────────────────────────

    def _build(self):
        # ── Top bar
        topbar = ctk.CTkFrame(self, fg_color=BG_SURFACE, corner_radius=0, height=58)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        # Logo
        logo = ctk.CTkFrame(topbar, fg_color=BG_SURFACE)
        logo.pack(side="left", padx=16)
        ctk.CTkLabel(logo, text="Job",
                     font=ctk.CTkFont("Segoe UI", 20, "bold"),
                     text_color=ACCENT, fg_color=BG_SURFACE).pack(side="left")
        ctk.CTkLabel(logo, text="Trackr",
                     font=ctk.CTkFont("Segoe UI", 20, "bold"),
                     text_color=TEXT_PRIMARY, fg_color=BG_SURFACE).pack(side="left")

        # Mode toggle
        mode_frame = ctk.CTkFrame(topbar, fg_color=BG_SURFACE2, corner_radius=20)
        mode_frame.pack(side="left", padx=20)
        self._seeker_btn = ctk.CTkButton(
            mode_frame, text="👤 Job Seeker", width=120, height=30,
            corner_radius=16, font=ctk.CTkFont("Segoe UI", 12, "bold"),
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=TEXT_PRIMARY,
            command=lambda: self._set_mode("seeker"))
        self._seeker_btn.pack(side="left", padx=3, pady=3)
        self._recruiter_btn = ctk.CTkButton(
            mode_frame, text="🏢 Recruiter", width=120, height=30,
            corner_radius=16, font=ctk.CTkFont("Segoe UI", 12),
            fg_color="transparent", hover_color=BG_SURFACE,
            text_color=TEXT_MUTED,
            command=lambda: self._set_mode("recruiter"))
        self._recruiter_btn.pack(side="left", padx=3, pady=3)

        # Search
        self._search_entry = ctk.CTkEntry(
            topbar, width=260, height=34,
            fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
            border_color=BORDER, corner_radius=20,
            placeholder_text="🔍  Search company, role, location…")
        self._search_entry.pack(side="left", padx=8)
        self._search_entry.bind("<KeyRelease>", self._on_search)

        # Status filter
        self._status_var = ctk.StringVar(value="All")
        self._status_menu = ctk.CTkOptionMenu(
            topbar, width=150, height=34,
            values=["All"] + SEEKER_STATUSES,
            variable=self._status_var,
            fg_color=BG_SURFACE2, text_color=TEXT_PRIMARY,
            button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=BG_SURFACE2, dropdown_text_color=TEXT_PRIMARY,
            corner_radius=8,
            command=self._on_filter_change)
        self._status_menu.pack(side="left", padx=4)

        # View toggle
        view_frame = ctk.CTkFrame(topbar, fg_color=BG_SURFACE2, corner_radius=8)
        view_frame.pack(side="left", padx=8)
        self._kanban_btn = ctk.CTkButton(
            view_frame, text="⬛ Board", width=80, height=28,
            corner_radius=6, font=ctk.CTkFont("Segoe UI", 11),
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=TEXT_PRIMARY,
            command=lambda: self._set_view("kanban"))
        self._kanban_btn.pack(side="left", padx=2, pady=2)
        self._list_btn = ctk.CTkButton(
            view_frame, text="☰ List", width=80, height=28,
            corner_radius=6, font=ctk.CTkFont("Segoe UI", 11),
            fg_color="transparent", hover_color=BG_SURFACE, text_color=TEXT_MUTED,
            command=lambda: self._set_view("list"))
        self._list_btn.pack(side="left", padx=2, pady=2)

        # Right buttons
        right_btns = ctk.CTkFrame(topbar, fg_color=BG_SURFACE)
        right_btns.pack(side="right", padx=12)
        ctk.CTkButton(right_btns, text="📊 Analytics", height=34, corner_radius=8,
                      fg_color=BG_SURFACE2, hover_color=BORDER, text_color=TEXT_SEC,
                      border_width=1, border_color=BORDER,
                      command=self._show_analytics).pack(side="left", padx=4)
        ctk.CTkButton(right_btns, text="📥 Export CSV", height=34, corner_radius=8,
                      fg_color=BG_SURFACE2, hover_color=BORDER, text_color=TEXT_SEC,
                      border_width=1, border_color=BORDER,
                      command=self._export_csv).pack(side="left", padx=4)
        self._add_btn = ctk.CTkButton(
            right_btns, text="＋ Add Application", height=34, corner_radius=8,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=TEXT_PRIMARY,
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            command=self._add_app)
        self._add_btn.pack(side="left", padx=4)

        # ── Main content area
        self._content = ctk.CTkFrame(self, fg_color=BG_BASE)
        self._content.pack(fill="both", expand=True, padx=0, pady=0)
        self._content.columnconfigure(0, weight=1)
        self._content.columnconfigure(1, weight=0)
        self._content.rowconfigure(0, weight=1)

        # Kanban
        self._kanban = KanbanBoard(self._content, self.db, self._mode, self._on_select_app)
        self._kanban.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)

        # List view
        self._list_frame = ctk.CTkFrame(self._content, fg_color=BG_SURFACE,
                                         corner_radius=12, border_width=1, border_color=BORDER)
        self._list_frame.rowconfigure(1, weight=1)
        self._list_frame.columnconfigure(0, weight=1)
        self._build_list_headers()

        # Detail panel (right)
        self._detail = DetailPanel(self._content, self.db, self._mode, self._refresh)
        self._detail.grid(row=0, column=1, sticky="nsew", padx=(0, 8), pady=8)
        self._detail.configure(width=320)

        # Analytics
        self._analytics = AnalyticsView(self._content, self.db, self._mode)

    def _build_list_headers(self):
        hdr = ctk.CTkFrame(self._list_frame, fg_color=BG_SURFACE2, corner_radius=0, height=36)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.pack_propagate(False)
        hdr.columnconfigure((2, 3), weight=1)
        for i, (label, w) in enumerate([
            ("", 36), ("Priority", 70), ("Company", 160),
            ("Role", 180), ("Status", 120), ("Location", 120),
            ("Salary", 120), ("Applied", 90), ("Follow-up", 90), ("", 60)
        ]):
            ctk.CTkLabel(hdr, text=label, width=w,
                         font=ctk.CTkFont("Segoe UI", 10, "bold"),
                         text_color=TEXT_MUTED, fg_color=BG_SURFACE2, anchor="w"
                         ).grid(row=0, column=i, sticky="w", padx=6, pady=8)

        self._list_scroll = ctk.CTkScrollableFrame(
            self._list_frame, fg_color=BG_SURFACE, corner_radius=0,
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT)
        self._list_scroll.grid(row=1, column=0, sticky="nsew")

    # ── Mode / View switchers ───────────────────────────────────────────────

    def _set_mode(self, mode: str):
        self._mode = mode
        self._kanban.mode  = mode
        self._detail.mode  = mode
        self._analytics.mode = mode
        self._filter_status = "All"
        self._status_var.set("All")

        statuses = SEEKER_STATUSES if mode == "seeker" else RECRUITER_STAGES
        self._status_menu.configure(values=["All"] + statuses)

        add_label = "＋ Add Application" if mode == "seeker" else "＋ Add Role"
        self._add_btn.configure(text=add_label)

        if mode == "seeker":
            self._seeker_btn.configure(fg_color=ACCENT, text_color=TEXT_PRIMARY)
            self._recruiter_btn.configure(fg_color="transparent", text_color=TEXT_MUTED)
        else:
            self._recruiter_btn.configure(fg_color=ACCENT, text_color=TEXT_PRIMARY)
            self._seeker_btn.configure(fg_color="transparent", text_color=TEXT_MUTED)

        self._detail._build_empty()
        self._refresh()

    def _set_view(self, view: str):
        self._view = view
        if view == "kanban":
            self._kanban_btn.configure(fg_color=ACCENT, text_color=TEXT_PRIMARY)
            self._list_btn.configure(fg_color="transparent", text_color=TEXT_MUTED)
            self._list_frame.grid_remove()
            self._analytics.pack_forget()
            self._analytics.grid_remove() if self._analytics.winfo_ismapped() else None
            self._kanban.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        else:
            self._list_btn.configure(fg_color=ACCENT, text_color=TEXT_PRIMARY)
            self._kanban_btn.configure(fg_color="transparent", text_color=TEXT_MUTED)
            self._kanban.grid_remove()
            self._analytics.grid_remove() if self._analytics.winfo_ismapped() else None
            self._list_frame.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        self._refresh()

    def _show_analytics(self):
        self._kanban.grid_remove()
        self._list_frame.grid_remove()
        self._analytics.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        self._analytics.refresh()

    # ── Data refresh ────────────────────────────────────────────────────────

    def _refresh(self):
        apps = self.db.get_applications(
            mode=self._mode,
            status=self._filter_status if self._filter_status != "All" else None,
            search=self._search or None
        )
        if self._view == "kanban":
            self._kanban.refresh(apps)
        else:
            self._refresh_list(apps)

    def _refresh_list(self, apps: list[dict]):
        for w in self._list_scroll.winfo_children():
            w.destroy()

        if not apps:
            ctk.CTkLabel(self._list_scroll,
                         text="No applications found. Click '＋ Add Application' to get started.",
                         font=ctk.CTkFont("Segoe UI", 13), text_color=TEXT_MUTED,
                         fg_color=BG_SURFACE).pack(pady=60)
            return

        for app in apps:
            sc = status_badge_color(app["status"])
            row = ctk.CTkFrame(self._list_scroll, fg_color=BG_SURFACE,
                               corner_radius=0, height=44, cursor="hand2")
            row.pack(fill="x")
            row.pack_propagate(False)
            row.columnconfigure((2, 3), weight=1)

            def _enter(e, r=row): r.configure(fg_color=BG_SURFACE2)
            def _leave(e, r=row): r.configure(fg_color=BG_SURFACE)
            def _click(e, a=app): self._on_select_app(a)
            row.bind("<Button-1>", _click)
            row.bind("<Enter>", _enter)
            row.bind("<Leave>", _leave)

            # Priority dot
            pl, pc = PRIORITY_LABELS.get(app["priority"], ("", TEXT_MUTED))
            ctk.CTkLabel(row, text="●", width=36,
                         font=ctk.CTkFont("Segoe UI", 12),
                         text_color=pc, fg_color="transparent"
                         ).grid(row=0, column=0, padx=6, sticky="w")

            ctk.CTkLabel(row, text=PRIORITY_STARS.get(app["priority"], ""), width=70,
                         font=ctk.CTkFont("Segoe UI", 9),
                         text_color=pc, fg_color="transparent"
                         ).grid(row=0, column=1, padx=4, sticky="w")

            ctk.CTkLabel(row, text=app["company"], width=160,
                         font=ctk.CTkFont("Segoe UI", 12, "bold"),
                         text_color=TEXT_PRIMARY, fg_color="transparent", anchor="w"
                         ).grid(row=0, column=2, padx=4, sticky="w")

            ctk.CTkLabel(row, text=app["role"], width=180,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_SEC, fg_color="transparent", anchor="w"
                         ).grid(row=0, column=3, padx=4, sticky="w")

            ctk.CTkLabel(row, text=f"● {app['status']}", width=120,
                         font=ctk.CTkFont("Segoe UI", 10, "bold"),
                         text_color=sc, fg_color="transparent", anchor="w"
                         ).grid(row=0, column=4, padx=4, sticky="w")

            ctk.CTkLabel(row, text=app.get("location") or "—", width=120,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=TEXT_MUTED, fg_color="transparent", anchor="w"
                         ).grid(row=0, column=5, padx=4, sticky="w")

            ctk.CTkLabel(row, text=salary_fmt(app.get("salary_min"), app.get("salary_max")), width=120,
                         font=ctk.CTkFont("Segoe UI", 11),
                         text_color=GREEN, fg_color="transparent", anchor="w"
                         ).grid(row=0, column=6, padx=4, sticky="w")

            ctk.CTkLabel(row, text=days_ago(app.get("date_applied")), width=90,
                         font=ctk.CTkFont("Segoe UI", 10),
                         text_color=TEXT_MUTED, fg_color="transparent"
                         ).grid(row=0, column=7, padx=4, sticky="w")

            fu = app.get("follow_up_date")
            fu_color = RED if (fu and fu <= date.today().isoformat()) else ORANGE
            ctk.CTkLabel(row, text=fmt_date(fu) if fu else "—", width=90,
                         font=ctk.CTkFont("Segoe UI", 10),
                         text_color=fu_color if fu else TEXT_MUTED,
                         fg_color="transparent"
                         ).grid(row=0, column=8, padx=4, sticky="w")

            acts = ctk.CTkFrame(row, fg_color="transparent")
            acts.grid(row=0, column=9, padx=6, sticky="e")
            ctk.CTkButton(acts, text="🗑", width=28, height=26, corner_radius=6,
                          fg_color=RED_LIGHT, hover_color=RED, text_color=RED,
                          command=lambda a=app: self._delete_app(a)
                          ).pack(side="left")

            ctk.CTkFrame(self._list_scroll, fg_color=BORDER, height=1).pack(fill="x")

    # ── CRUD ────────────────────────────────────────────────────────────────

    def _add_app(self):
        dlg = AppDialog(self, mode=self._mode)
        self.wait_window(dlg)
        if dlg.result:
            self.db.add_application(dlg.result)
            self._refresh()

    def _on_select_app(self, app: dict):
        self._selected_app = app
        full = self.db.get_application(app["id"])
        self._detail.load(full)

    def _delete_app(self, app: dict):
        if messagebox.askyesno("Delete",
                               f"Delete {app['company']} — {app['role']}?\nThis cannot be undone.",
                               parent=self):
            self.db.delete_application(app["id"])
            self._detail._build_empty()
            self._refresh()

    def _on_search(self, event=None):
        self._search = self._search_entry.get().strip()
        self._refresh()

    def _on_filter_change(self, value: str):
        self._filter_status = value
        self._refresh()

    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialfile=f"jobtrackr_{self._mode}_{date.today().isoformat()}.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            parent=self
        )
        if path:
            self.db.export_csv(path, mode=self._mode)
            messagebox.showinfo("Exported", f"Data saved to:\n{path}", parent=self)

    def _check_reminders(self):
        due = self.db.get_due_reminders()
        if due:
            titles = "\n".join(f"• {r['title']} (due {r['due_date']})" for r in due[:5])
            if messagebox.askyesno("⏰ Reminders Due",
                                   f"You have {len(due)} due reminder(s):\n\n{titles}\n\nMark all as done?",
                                   parent=self):
                for r in due:
                    self.db.mark_reminder_done(r["id"])


# ── Entry ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import tkinter.simpledialog as simpledialog_module
    import tkinter as tk_module
    tk_module.simpledialog = simpledialog_module
    app = JobTrackr()
    app.mainloop()
