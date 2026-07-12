# EcoSphere — ESG Management Platform

A full-stack ESG (Environmental, Social, Governance) platform built to the challenge spec: carbon accounting, CSR/social engagement, governance & compliance, and a full gamification layer (challenges, XP, badges, rewards, leaderboards), unified into one dashboard with reporting.

**Stack**
- Backend: FastAPI + SQLAlchemy + SQLite (zero external DB setup required)
- Frontend: HTML/CSS/vanilla JS single-page dashboard + Chart.js (no build step required)

## 1. What's included

```
ecosphere/
  backend/
    main.py            # All API routes (Environmental, Social, Governance, Gamification, Reports, Settings)
    models.py           # SQLAlchemy models — every entity from the spec's data model
    schemas.py           # Pydantic request/response schemas
    business_logic.py    # Scoring engine, badge auto-award, notifications, emission calc, overdue flags
    database.py          # DB engine/session
    seed.py             # Populates realistic demo data (departments, employees, transactions, etc.)
    requirements.txt
  frontend/
    index.html
    css/style.css
    js/app.js            # Full SPA: dashboard, 4 core modules, reports, settings
  README.md (this file)
```

## 2. Business rules implemented

- **Weighted ESG scoring**: Environmental 40% / Social 30% / Governance 30% by default, configurable in Settings. Department scores roll up into an overall organization score.
- **Auto Emission Calculation**: toggle in Settings — when on, CO2e is computed automatically from quantity × emission factor.
- **Evidence Requirement**: toggle in Settings — when on, CSR/Challenge participation cannot be approved without a proof file.
- **Badge Auto-Award**: toggle in Settings — badges unlock automatically the moment an employee's XP / completed-challenge count / CSR count crosses the badge's threshold.
- **Reward Redemption**: redeeming deducts points and decrements stock; blocked if insufficient points or no stock.
- **Compliance Issue Ownership**: every issue requires an Owner + Due Date; issues automatically flip to "Overdue" and trigger a notification once the due date passes.
- **Notifications**: generated for new compliance issues, CSR/Challenge approval decisions, policy reminders, and badge unlocks — each independently toggleable.
- **Challenge lifecycle**: Draft → Active → Under Review → Completed, or Archived at any point (visualized as a kanban board in the UI).

## 3. Setup — step by step

### Prerequisites
- Python 3.10+ installed
- A modern browser (Chrome/Edge/Firefox)

### Step 1 — Backend

```bash
cd ecosphere/backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt

# create + populate the demo database (safe to re-run — it resets the DB each time)
python seed.py

# start the API
uvicorn main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`. Interactive API docs (Swagger UI) are auto-generated at `http://localhost:8000/docs` — useful for testing any endpoint directly.

### Step 2 — Frontend

The frontend is plain static files, so any static server works. From the `frontend` folder:

```bash
cd ecosphere/frontend
python -m http.server 5500
```

Then open `http://localhost:5500` in your browser. (Opening `index.html` directly by double-clicking also works in most browsers, but a local server avoids occasional CORS/file:// quirks.)

The frontend talks to the API at `http://localhost:8000/api` — this is set in `frontend/js/app.js` at the top (`API_BASE`). Change it there if you deploy the backend elsewhere.

### Step 3 — Explore

- **Dashboard**: overall ESG compass score, department ranking chart, live notifications.
- **Environmental**: log carbon transactions, configure emission factors, track goals.
- **Social**: create CSR activities, approve/reject employee participation, view diversity & training metrics.
- **Governance**: manage policies, audits and compliance issues (auto-flags overdue items).
- **Gamification**: drag challenges through their lifecycle via the status dropdown, watch the leaderboard, redeem rewards on behalf of an employee.
- **Reports**: one-click Environmental / Social / Governance / ESG Summary reports, plus a custom report builder with CSV export.
- **Settings**: adjust ESG scoring weights and every business-rule toggle described above.

## 4. Notes on the data model

Every Master Data and Transactional Data entity from the spec is modeled 1:1 in `models.py` (Department, Category, Emission Factor, Product ESG Profile, Environmental Goal, ESG Policy, Badge, Reward, Carbon Transaction, CSR Activity, Employee Participation, Challenge, Challenge Participation, Policy Acknowledgement, Audit, Compliance Issue, Department Score), plus supporting tables (Employee, EmployeeBadge, RewardRedemption, Notification, ESGConfig) needed to make the workflow function end-to-end.

## 5. Extending this project

- Swap SQLite for Postgres/MySQL by changing `SQLALCHEMY_DATABASE_URL` in `database.py` — the SQLAlchemy models need no changes.
- Add authentication (e.g. simple JWT login) if you need per-employee logins instead of the admin-style dashboard used here.
- The Custom Report Builder's CSV export can be extended to PDF/Excel using the same filtered `rows` the endpoint already returns.
