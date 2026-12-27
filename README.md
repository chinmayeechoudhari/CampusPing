# CampusPing

**A notice assistant for colleges that turns noisy circular PDFs and messages into a personalised, explainable feed with deadline reminders.**

Circulars arrive in one WhatsApp group and get missed. **CampusPing** extracts dates, actions, and target audiences from public circulars using the Gemini API, lets approved staff confirm every draft with an evidence line from the original text, stores everything in Supabase (Postgres + Row Level Security), and delivers personalised feeds + Telegram reminders—showing each student *what* applies to them, *by when*, and **why**.

---

## Key Features (Steps 0–7 Complete)
- **Explainable matching (`matching.py`):** Every notice card shows *why* you received it plus the exact evidence sentence from the circular.
- **Zero silent misses:** If the target audience is uncertain or empty, CampusPing shows the notice to everyone and flags it for staff review.
- **Privacy-first AI (`pii_guard.py` + `extractor.py`):** Scans locally for phone numbers and roll/PRN numbers before anything is sent to Gemini, requires staff confirmation that no student names are present, and validates structured JSON (`pydantic`).
- **Local PDF parsing (`pdf_reader.py`):** Extracts text from PDFs locally with `pdfplumber` and warns staff on scanned/image-only PDFs.
- **Supabase Auth & RLS (`db.py` + `supabase_schema.sql`):** Persistent Postgres database with Row Level Security (`students`, `staff`, `notices`, `student_notice`). Only approved staff can publish; students can mark notices **Done** or delete their profile data.
- **FastAPI Backend (`api.py`):** Reusable REST endpoints (`/health`, `/extract`, `/feed`, `/notices/{id}/done`) with Bearer JWT auth and auto-generated `/docs`.
- **Telegram Reminders (`reminders.py` + `.github/workflows/daily_reminders.yml`):** One-time `/start <code>` account linking and a daily `Asia/Kolkata` GitHub Actions job sending reminders **4, 3, 1, and 0 days** before each deadline (skipping `done` notices and preventing duplicates).
- **Evaluation Harness (`evaluate.py`):** Scores date accuracy, audience accuracy, and `wrongly_hidden` on labelled dev/test datasets (`data/`).

---

## Architecture
```text
PDF / Text Circular
   │
   ▼  (pdf_reader.py — local pdfplumber + scanned PDF check)
Raw Circular Text
   │
   ▼  (pii_guard.py — local phone/roll scan + staff confirmation)
Gemini API Structured Extraction  (extractor.py + Pydantic)
   │
   ▼
Staff Confirmation Screen  (app.py — Streamlit)
   │
   ▼  (db.py — Supabase Postgres + Row Level Security)
Saved Notices ──► FastAPI (api.py) / Streamlit Feed (matching.py)
   │
   ▼  (reminders.py + GitHub Actions daily 8:30 AM IST)
Telegram Reminders (4, 3, 1, 0 days before, until marked Done)
```

---

## Project Structure
| File | Purpose |
| :--- | :--- |
| `app.py` | Streamlit UI: Supabase login, profile + Telegram linking, personalised feed, PDF/AI posting |
| `api.py` | FastAPI backend (`/health`, `/extract`, `/feed`, `/notices/{id}/done`) |
| `matching.py` | Deterministic rule-based audience matching + match reason generator |
| `extractor.py` | Gemini API structured extraction (`NoticeExtraction` Pydantic schema) |
| `pii_guard.py` | Local regex check for phone numbers and roll/PRN numbers |
| `pdf_reader.py` | Local PDF text extraction (`pdfplumber`) + scanned PDF warning |
| `db.py` | Supabase Auth & Postgres CRUD helpers |
| `reminders.py` | `Asia/Kolkata` reminder engine + Telegram Bot API integration |
| `evaluate.py` | Evaluation harness scoring date accuracy, audience match, and `wrongly_hidden` |
| `supabase_schema.sql` | Postgres tables, Row Level Security (RLS) policies, and role grants |
| `.github/workflows/` | `daily_reminders.yml` scheduled GitHub Actions workflow |
| `tests/` | `pytest` unit & API test suite (`28` tests passing) |

---

## Quick Start (Local)
1. **Clone & create virtual environment**
   ```powershell
   git clone https://github.com/chinmayeechoudhari/CampusPing.git
   cd CampusPing
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Configure environment variables**
   ```powershell
   copy .env.example .env
   ```
   Fill in `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SECRET_KEY`, and `TELEGRAM_BOT_TOKEN` in `.env` (never commit `.env`).
3. **Set up Supabase**
   Run `supabase_schema.sql` in your Supabase SQL Editor.
4. **Run tests**
   ```powershell
   python -m pytest -v
   ```
5. **Launch Streamlit or FastAPI**
   ```powershell
   streamlit run app.py
   # or
   uvicorn api:app --reload
   ```

---

## Roadmap Progress
- [x] **Step 0–1:** Project setup, local Streamlit app, deterministic matching, and unit tests
- [x] **Step 2:** Gemini API structured extraction, Pydantic validation, PII guard, and staff confirmation
- [x] **Step 3:** Local PDF text extraction (`pdfplumber`) and scanned-PDF detection
- [x] **Step 4:** Evaluation harness (`evaluate.py`) with dev/test split
- [x] **Step 5:** Supabase database, authentication, and Row Level Security (RLS)
- [x] **Step 6:** FastAPI backend
- [x] **Step 7:** Telegram bot linking & daily `Asia/Kolkata` reminder job
- [ ] **Step 8:** Deploy to Streamlit Community Cloud, run final test-set evaluation, and publish metrics
- [ ] **Steps 9–11:** Custom ML classifier, Ask-the-notices RAG (`pgvector`), Docker & CI
