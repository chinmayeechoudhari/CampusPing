# CampusPing

**A notice assistant for colleges that turns noisy circular PDFs and messages into a personalised, explainable feed with deadline reminders.**

Circulars arrive in one WhatsApp group and get missed. **CampusPing** extracts dates, actions, and target audiences from public circulars using the Gemini API, lets staff confirm every draft with an evidence line from the original text, and shows each student *only* what applies to them—and **why**.

---

## Why CampusPing?
- **Explainable matching:** Every notice card shows *why* you received it plus the exact evidence sentence from the circular.
- **Zero silent misses:** If the target audience is uncertain or empty, CampusPing shows the notice to everyone and flags it for staff review rather than silently hiding it.
- **Privacy-first AI:** A local PII guard (`pii_guard.py`) scans for phone numbers and roll/PRN numbers before anything is sent to Gemini, and staff confirm no student names are present.
- **Human-in-the-loop:** AI produces a validated draft (`pydantic`); staff review and edit before publishing.

---

## How It Works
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
   ▼  (matching.py — deterministic year/branch/division/group rules)
Personalised Student Feed + Reasons
```

---

## Project Structure
| File | Purpose |
| :--- | :--- |
| `app.py` | Streamlit UI: student profile switcher, personalised feed, PDF/AI draft posting |
| `matching.py` | Deterministic rule-based audience matching + match reason generator |
| `extractor.py` | Gemini API structured extraction (`NoticeExtraction` Pydantic schema) |
| `pii_guard.py` | Local regex check for phone numbers and roll/PRN numbers |
| `pdf_reader.py` | Local PDF text extraction (`pdfplumber`) + scanned PDF warning |
| `evaluate.py` | Evaluation harness scoring date accuracy, audience match, and `wrongly_hidden` |
| `data/` | `dev_notices.json` (tuning set) and `test_notices.json` (held-out final test set) |
| `tests/` | `pytest` unit test suite (`18` tests) |
| `LEARNING_LOG.md` | Engineering decisions, progress, and bugs fixed |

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
   Add your free-tier `GEMINI_API_KEY` from Google AI Studio to `.env` (never commit `.env`).
3. **Run tests**
   ```powershell
   python -m pytest -v
   ```
4. **Launch the app**
   ```powershell
   streamlit run app.py
   ```

---

## Roadmap Progress
- [x] **Step 0–1:** Project setup, local Streamlit app, deterministic matching, and unit tests
- [x] **Step 2:** Gemini API structured extraction, Pydantic validation, PII guard, and staff confirmation
- [x] **Step 3:** Local PDF text extraction (`pdfplumber`) and scanned-PDF detection
- [x] **Step 4:** Evaluation harness (`evaluate.py`) with dev/test split
- [ ] **Step 5:** Supabase database, authentication, and Row Level Security (RLS)
- [ ] **Step 6:** FastAPI backend
- [ ] **Step 7:** Telegram bot onboarding & scheduled reminder job
- [ ] **Step 8:** Deployment, real pilot evaluation, and final metrics
