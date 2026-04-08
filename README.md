# JobTrackr

A dual-mode job application and recruitment tracker built with Python and CustomTkinter. Designed for both job seekers managing their search and recruiters/hiring managers tracking candidate pipelines — all in one dark-themed desktop app.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-6C63FF) ![SQLite](https://img.shields.io/badge/Storage-SQLite-green) ![License](https://img.shields.io/badge/License-MIT-orange)

---

## Features

### 👤 Job Seeker Mode
- Track every application with company, role, status, salary range, location, source, and contact info
- **Kanban board view** — drag-style columns: Wishlist → Applied → Phone Screen → Interview → Offer → Rejected
- **List view** — sortable table with all details at a glance
- Log **interview rounds** per application (type, date, interviewers, outcome)
- Set **follow-up reminders** with due-date alerts on launch
- Track **resume versions** per application
- **Priority system** (Low / Medium / High) with star indicators

### 🏢 Recruiter Mode
- Track open roles as parent records with full candidate pipelines underneath
- Manage candidates through stages: New → Screening → Phone Screen → Interview → Final Round → Offer Sent → Hired
- Rate candidates and track their source
- View full pipeline per role

### 📊 Analytics Dashboard (both modes)
- Response rate, interview rate, offer rate
- Applications by status (horizontal bar charts)
- Monthly application trend (last 6 months)
- Source breakdown (LinkedIn, Indeed, Referral, etc.)
- Top companies applied to
- Recruiter: hire rate, pipeline by stage

### General
- 🔍 Live search across company, role, and location
- 🏷 Status filter dropdown
- 📥 CSV export for current mode
- ⏰ Reminder system with on-launch due-date popup
- 🔗 One-click open job description URL in browser
- Fully local — no accounts, no internet required

---

## Installation

```bash
pip install customtkinter pillow
```

## Run

```bash
python main.py
```

## Project Structure

```
job_tracker/
├── main.py          # GUI application
├── database.py      # SQLite database layer
├── jobtrackr.db     # Auto-created on first run
└── README.md
```

## Usage

1. **Launch** — `python main.py`
2. **Choose your mode** — toggle between Job Seeker and Recruiter at the top
3. **Add an application** — click `＋ Add Application` and fill in the details
4. **Switch views** — toggle between Board (Kanban) and List view
5. **Click any card/row** to open the detail panel on the right
6. **Log interviews** from the detail panel
7. **View Analytics** — click the Analytics button in the top bar
8. **Export** your data anytime as CSV
