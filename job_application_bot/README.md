# AutoJob Apply — AI Job Application Automation System

A production-ready, modular Python system that discovers job postings, filters them by advanced criteria, sends personalised application emails via the official Gmail API, persists all state in a SQLite database, and serves a beautiful glassmorphism web dashboard via FastAPI.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI Web Server (port 8000)               │
│                                                                  │
│  GET  /          →  Glassmorphism Dashboard (static/index.html)  │
│  GET  /api/stats →  Live counters + daily chart data             │
│  GET  /api/jobs  →  Filtered job list from SQLite                │
│  POST /api/jobs/import → Parse & store CSV into DB               │
│  POST /api/apply/run   → Background email dispatch               │
│  GET  /api/applications → Full dispatch history                  │
└──────┬───────────────────────────────────────────────────────────┘
       │
       ▼
  worker.py  (background pipeline)
       │
       ├── job_filter.py   → SQLAlchemy query (title/type/location/experience/remote/hours)
       ├── duplicate_checker.py → DB check prevents double-emailing
       ├── email_template.py   → HTML + plain-text body renderer
       └── gmail_sender.py     → OAuth 2.0 → Gmail API → PDF attachment → retry
       │
       ▼
  SQLite (data/automation.db)  ←→  models.py (Job + Application tables)
```

---

## Folder Structure

```
job_application_bot/
│
├── main.py                 # FastAPI app + all REST endpoints
├── worker.py               # Background application pipeline
├── config.py               # Settings loader (.env + pathlib paths)
├── database.py             # SQLAlchemy engine + session provider
├── models.py               # ORM: Job, Application tables
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── verify_api.py           # Quick REST endpoint smoke-test
│
├── modules/
│   ├── job_loader.py       # CSV → list[dict] parser (pandas)
│   ├── job_filter.py       # SQLAlchemy query builder
│   ├── duplicate_checker.py# DB-backed duplicate guard
│   ├── email_template.py   # HTML + plaintext email renderer
│   ├── gmail_sender.py     # OAuth2 auth + MIME build + send + retry
│   ├── logger.py           # Dual-target logger (file + console)
│   └── utils.py            # Email validator, datetime parser, PDF gen
│
├── static/
│   ├── index.html          # Web dashboard
│   ├── css/style.css       # Glassmorphism dark theme
│   └── js/app.js           # Chart.js + fetch API controller
│
├── data/
│   └── jobs.csv            # Sample job dataset
│
├── resume/
│   └── resume.pdf          # Candidate resume (auto-generated in dry-run)
│
├── logs/
│   └── automation.log      # Rotating text log
│
└── tests/
    ├── test_automation.py  # Pure unit tests (utils + templates)
    └── test_system.py      # Integration tests (DB + worker + API)
```

---

## Installation

**Prerequisites**: Python 3.12+, pip

```bash
# 1 — Clone / copy the project folder
cd "d:/Job Bot/job_application_bot"

# 2 — Install dependencies
pip install -r requirements.txt

# 3 — Copy the environment template
copy .env.example .env
```

---

## Configuration (`.env`)

| Variable | Description | Default |
|---|---|---|
| `EMAIL_ADDRESS` | Your Gmail address | *(required for live send)* |
| `CLIENT_SECRET` | Path to `credentials.json` from Google Cloud | `credentials.json` |
| `TOKEN_PATH` | OAuth token cache file | `token.json` |
| `RESUME_PATH` | Path to candidate PDF resume | `resume/resume.pdf` |
| `DATABASE_URL` | SQLAlchemy connection string | `sqlite:///data/automation.db` |

---

## Google Cloud Gmail API Setup

### Step 1 — Create a Google Cloud Project
1. Visit [Google Cloud Console](https://console.cloud.google.com).
2. Click the project dropdown → **New Project** → name it `Job-Application-Bot`.

### Step 2 — Enable the Gmail API
1. Go to **APIs & Services → Library**.
2. Search **Gmail API** → click **Enable**.

### Step 3 — Configure OAuth Consent Screen
1. Go to **APIs & Services → OAuth consent screen**.
2. Choose **External** → **Create**.
3. Fill in App name, support email, and developer email.
4. On the **Test Users** page, add your Gmail address.

### Step 4 — Download OAuth Credentials
1. Go to **APIs & Services → Credentials**.
2. Click **+ Create Credentials → OAuth client ID**.
3. Choose **Desktop app** → click **Create**.
4. Download the JSON file and rename it to `credentials.json`.
5. Place `credentials.json` in the `job_application_bot/` root directory.

### Step 5 — First-Run Authentication
The first time you run a live (non-dry-run) dispatch, a browser tab will open for Google sign-in. After approval, `token.json` is saved locally and reused for all future runs.

---

## Running Locally

### Option A — Dev server (with hot reload)
```bash
uvicorn main:app --reload --port 8000
```

### Option B — Direct launch
```bash
python main.py
```

Open **http://localhost:8000** in your browser to access the dashboard.

---

## Running with Docker

```bash
# Build and start
docker-compose up --build

# Run in background
docker-compose up -d --build
```

The app will be available at **http://localhost:8000**.

> **Note**: Place your `credentials.json` and `resume/resume.pdf` in the project folder before building — they are bind-mounted into the container via `docker-compose.yml`.

---

## Dashboard Usage

| Action | How |
|---|---|
| **Import jobs** | Upload a CSV or click "Load Default jobs.csv" |
| **Filter jobs** | Set Title, Type, Location, Experience, Remote, Hours in the sidebar |
| **Dry-Run** | Toggle "Dry-Run Mode" ON (default) — simulates send, no real emails |
| **Live send** | Toggle "Dry-Run Mode" OFF — authenticates with Gmail and sends real emails |
| **View results** | Check "Dispatch History" tab + stat cards update automatically |

---

## REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web dashboard |
| `GET` | `/api/stats` | Counters + daily statistics |
| `GET` | `/api/jobs` | List jobs (supports query filters) |
| `POST` | `/api/jobs/import` | Import CSV (upload or default file) |
| `POST` | `/api/apply/run` | Trigger background email dispatch |
| `GET` | `/api/applications` | Full application history |

Query params for `/api/apply/run`: `title`, `emp_type`, `location`, `experience`, `remote`, `hours`, `dry_run`, `max_retries`

---

## Running Tests

```bash
python -m unittest discover -s tests
```

- **`test_automation.py`** — Pure unit tests: email validator, datetime parser, template renderer
- **`test_system.py`** — Integration tests: SQLAlchemy ORM, worker pipeline (dry-run + duplicate), FastAPI endpoints

---

## Sample `jobs.csv` Format

```csv
Job Title,Company,Recruiter Name,Recruiter Email,Employment Type,Posted Time,Job URL,Location,Experience,Remote/Hybrid/Onsite
Java Developer,TechSoft Corp,Alice Johnson,alice@company.com,Contract,2 hours ago,https://example.com/job1,London,Senior,Remote
```

**Posted Time** accepts:
- Relative strings: `2 hours ago`, `just now`, `yesterday`, `3 days ago`
- Absolute datetime: `2026-07-07 10:30:00`

---

## Future Improvements

1. **Official Job Board API integrations** — LinkedIn, Indeed, or ZipRecruiter APIs when terms permit.
2. **AI cover letter personalisation** — Use an LLM to tailor the email body to each job description.
3. **PostgreSQL support** — Switch `DATABASE_URL` to a Postgres connection string for production scale.
4. **Follow-up scheduler** — Auto-send follow-up emails N days after the initial application.
5. **Resume version management** — Match different resume PDFs to different job categories.
6. **Authentication** — Add API key or OAuth login to the web dashboard for multi-user support.
