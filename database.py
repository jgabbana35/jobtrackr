"""
JobTrackr — Database layer
SQLite backend for both Job Seeker and Recruiter modes.
"""

import sqlite3
import csv
from datetime import datetime, date
from pathlib import Path

DB_PATH = Path(__file__).parent / "jobtrackr.db"

SEEKER_STATUSES  = ["Wishlist", "Applied", "Phone Screen", "Interview", "Offer", "Rejected", "Withdrawn"]
RECRUITER_STAGES = ["New",      "Screening", "Phone Screen", "Interview", "Final Round", "Offer Sent", "Hired", "Rejected"]

STATUS_COLORS = {
    # Seeker
    "Wishlist":     "#475569",
    "Applied":      "#6C63FF",
    "Phone Screen": "#00D4FF",
    "Interview":    "#F59E0B",
    "Offer":        "#10B981",
    "Rejected":     "#EF4444",
    "Withdrawn":    "#64748B",
    # Recruiter
    "New":          "#475569",
    "Screening":    "#6C63FF",
    "Final Round":  "#F97316",
    "Offer Sent":   "#10B981",
    "Hired":        "#059669",
}


class DB:
    def __init__(self):
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS applications (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                mode            TEXT    NOT NULL DEFAULT 'seeker',
                company         TEXT    NOT NULL,
                role            TEXT    NOT NULL,
                status          TEXT    NOT NULL DEFAULT 'Applied',
                priority        INTEGER NOT NULL DEFAULT 2,
                location        TEXT,
                salary_min      REAL,
                salary_max      REAL,
                job_url         TEXT,
                contact_name    TEXT,
                contact_email   TEXT,
                contact_phone   TEXT,
                date_applied    TEXT,
                date_updated    TEXT,
                follow_up_date  TEXT,
                notes           TEXT,
                resume_version  TEXT,
                source          TEXT,
                remote          INTEGER DEFAULT 0,
                created_at      TEXT    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS interviews (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id          INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
                round_name      TEXT    NOT NULL,
                interview_date  TEXT,
                interview_type  TEXT,
                interviewers    TEXT,
                notes           TEXT,
                outcome         TEXT,
                created_at      TEXT    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS candidates (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id         INTEGER NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
                name            TEXT    NOT NULL,
                email           TEXT,
                phone           TEXT,
                stage           TEXT    NOT NULL DEFAULT 'New',
                resume_url      TEXT,
                linkedin_url    TEXT,
                source          TEXT,
                rating          INTEGER DEFAULT 0,
                notes           TEXT,
                date_applied    TEXT,
                follow_up_date  TEXT,
                created_at      TEXT    DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS reminders (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                ref_type        TEXT    NOT NULL,
                ref_id          INTEGER NOT NULL,
                title           TEXT    NOT NULL,
                due_date        TEXT    NOT NULL,
                done            INTEGER DEFAULT 0,
                created_at      TEXT    DEFAULT CURRENT_TIMESTAMP
            );
        """)
        self.conn.commit()

    # ── Applications ──────────────────────────────────────────────────────

    def add_application(self, data: dict) -> int:
        data.setdefault("date_applied", date.today().isoformat())
        data.setdefault("date_updated", date.today().isoformat())
        cols = ", ".join(data.keys())
        placeholders = ", ".join("?" * len(data))
        cur = self.conn.execute(
            f"INSERT INTO applications ({cols}) VALUES ({placeholders})",
            list(data.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def update_application(self, app_id: int, data: dict):
        data["date_updated"] = date.today().isoformat()
        sets = ", ".join(f"{k}=?" for k in data)
        self.conn.execute(
            f"UPDATE applications SET {sets} WHERE id=?",
            list(data.values()) + [app_id]
        )
        self.conn.commit()

    def delete_application(self, app_id: int):
        self.conn.execute("DELETE FROM applications WHERE id=?", (app_id,))
        self.conn.commit()

    def get_applications(self, mode: str = "seeker", status: str | None = None,
                         search: str | None = None, priority: int | None = None) -> list[dict]:
        query = "SELECT * FROM applications WHERE mode=?"
        params: list = [mode]
        if status and status != "All":
            query += " AND status=?"
            params.append(status)
        if priority:
            query += " AND priority=?"
            params.append(priority)
        if search:
            query += " AND (company LIKE ? OR role LIKE ? OR location LIKE ?)"
            s = f"%{search}%"
            params += [s, s, s]
        query += " ORDER BY priority DESC, date_updated DESC"
        rows = self.conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_application(self, app_id: int) -> dict | None:
        row = self.conn.execute("SELECT * FROM applications WHERE id=?", (app_id,)).fetchone()
        return dict(row) if row else None

    def update_status(self, app_id: int, status: str):
        self.conn.execute(
            "UPDATE applications SET status=?, date_updated=? WHERE id=?",
            (status, date.today().isoformat(), app_id)
        )
        self.conn.commit()

    # ── Interviews ────────────────────────────────────────────────────────

    def add_interview(self, data: dict) -> int:
        cols = ", ".join(data.keys())
        placeholders = ", ".join("?" * len(data))
        cur = self.conn.execute(
            f"INSERT INTO interviews ({cols}) VALUES ({placeholders})",
            list(data.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def get_interviews(self, app_id: int) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM interviews WHERE app_id=? ORDER BY interview_date DESC",
            (app_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_interview(self, iid: int):
        self.conn.execute("DELETE FROM interviews WHERE id=?", (iid,))
        self.conn.commit()

    # ── Candidates (Recruiter) ────────────────────────────────────────────

    def add_candidate(self, data: dict) -> int:
        data.setdefault("date_applied", date.today().isoformat())
        cols = ", ".join(data.keys())
        placeholders = ", ".join("?" * len(data))
        cur = self.conn.execute(
            f"INSERT INTO candidates ({cols}) VALUES ({placeholders})",
            list(data.values())
        )
        self.conn.commit()
        return cur.lastrowid

    def update_candidate(self, cid: int, data: dict):
        sets = ", ".join(f"{k}=?" for k in data)
        self.conn.execute(
            f"UPDATE candidates SET {sets} WHERE id=?",
            list(data.values()) + [cid]
        )
        self.conn.commit()

    def delete_candidate(self, cid: int):
        self.conn.execute("DELETE FROM candidates WHERE id=?", (cid,))
        self.conn.commit()

    def get_candidates(self, role_id: int, stage: str | None = None) -> list[dict]:
        query = "SELECT * FROM candidates WHERE role_id=?"
        params: list = [role_id]
        if stage and stage != "All":
            query += " AND stage=?"
            params.append(stage)
        query += " ORDER BY rating DESC, created_at DESC"
        rows = self.conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def update_candidate_stage(self, cid: int, stage: str):
        self.conn.execute("UPDATE candidates SET stage=? WHERE id=?", (stage, cid))
        self.conn.commit()

    # ── Reminders ─────────────────────────────────────────────────────────

    def add_reminder(self, ref_type: str, ref_id: int, title: str, due_date: str):
        self.conn.execute(
            "INSERT INTO reminders (ref_type, ref_id, title, due_date) VALUES (?,?,?,?)",
            (ref_type, ref_id, title, due_date)
        )
        self.conn.commit()

    def get_due_reminders(self) -> list[dict]:
        today = date.today().isoformat()
        rows = self.conn.execute(
            "SELECT * FROM reminders WHERE done=0 AND due_date <= ? ORDER BY due_date",
            (today,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_upcoming_reminders(self, days: int = 7) -> list[dict]:
        from datetime import timedelta
        today = date.today()
        future = (today + timedelta(days=days)).isoformat()
        rows = self.conn.execute(
            "SELECT r.*, a.company, a.role FROM reminders r "
            "LEFT JOIN applications a ON r.ref_type='app' AND r.ref_id=a.id "
            "WHERE r.done=0 AND r.due_date BETWEEN ? AND ? ORDER BY r.due_date",
            (today.isoformat(), future)
        ).fetchall()
        return [dict(r) for r in rows]

    def mark_reminder_done(self, rid: int):
        self.conn.execute("UPDATE reminders SET done=1 WHERE id=?", (rid,))
        self.conn.commit()

    # ── Analytics ─────────────────────────────────────────────────────────

    def get_seeker_analytics(self) -> dict:
        rows = self.conn.execute(
            "SELECT status, COUNT(*) as cnt FROM applications WHERE mode='seeker' GROUP BY status"
        ).fetchall()
        by_status = {r["status"]: r["cnt"] for r in rows}
        total = sum(by_status.values())

        # Response rate = (anything past Applied) / total
        responded = sum(v for k, v in by_status.items()
                        if k not in ("Wishlist", "Applied"))
        response_rate = round(responded / total * 100, 1) if total else 0

        # Interview rate
        interviewed = sum(v for k, v in by_status.items()
                          if k in ("Phone Screen", "Interview", "Offer", "Final Round"))
        interview_rate = round(interviewed / total * 100, 1) if total else 0

        # Offer rate
        offers = by_status.get("Offer", 0)
        offer_rate = round(offers / total * 100, 1) if total else 0

        # Avg days applied to first response (approximation from date fields)
        # Top companies by application count
        top_companies = self.conn.execute(
            "SELECT company, COUNT(*) as cnt FROM applications WHERE mode='seeker' "
            "GROUP BY company ORDER BY cnt DESC LIMIT 5"
        ).fetchall()

        # Applications by month
        by_month = self.conn.execute(
            "SELECT strftime('%Y-%m', date_applied) as month, COUNT(*) as cnt "
            "FROM applications WHERE mode='seeker' AND date_applied IS NOT NULL "
            "GROUP BY month ORDER BY month DESC LIMIT 6"
        ).fetchall()

        # Source breakdown
        by_source = self.conn.execute(
            "SELECT source, COUNT(*) as cnt FROM applications WHERE mode='seeker' AND source IS NOT NULL "
            "GROUP BY source ORDER BY cnt DESC"
        ).fetchall()

        return {
            "total":         total,
            "by_status":     by_status,
            "response_rate": response_rate,
            "interview_rate": interview_rate,
            "offer_rate":    offer_rate,
            "top_companies": [dict(r) for r in top_companies],
            "by_month":      [dict(r) for r in by_month],
            "by_source":     [dict(r) for r in by_source],
        }

    def get_recruiter_analytics(self) -> dict:
        total_roles = self.conn.execute(
            "SELECT COUNT(*) FROM applications WHERE mode='recruiter'"
        ).fetchone()[0]
        total_candidates = self.conn.execute(
            "SELECT COUNT(*) FROM candidates"
        ).fetchone()[0]
        hired = self.conn.execute(
            "SELECT COUNT(*) FROM candidates WHERE stage='Hired'"
        ).fetchone()[0]
        by_stage = self.conn.execute(
            "SELECT stage, COUNT(*) as cnt FROM candidates GROUP BY stage"
        ).fetchall()
        pipeline = {r["stage"]: r["cnt"] for r in by_stage}
        hire_rate = round(hired / total_candidates * 100, 1) if total_candidates else 0
        by_source = self.conn.execute(
            "SELECT source, COUNT(*) as cnt FROM candidates WHERE source IS NOT NULL "
            "GROUP BY source ORDER BY cnt DESC"
        ).fetchall()
        return {
            "total_roles":      total_roles,
            "total_candidates": total_candidates,
            "hired":            hired,
            "hire_rate":        hire_rate,
            "pipeline":         pipeline,
            "by_source":        [dict(r) for r in by_source],
        }

    # ── Export ────────────────────────────────────────────────────────────

    def export_csv(self, path: str, mode: str = "seeker"):
        apps = self.get_applications(mode=mode)
        if not apps:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=apps[0].keys())
            writer.writeheader()
            writer.writerows(apps)
