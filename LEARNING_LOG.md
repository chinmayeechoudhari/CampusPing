# CampusPing Learning Log

## Step 0: Setup, Virtual Environment, and Git (2026-12-26)
- **Built:**
  - Verified Python `3.11.9`, `pip 26.2.2`, and Git `main` branch in `C:\Users\Chinmayee\campusping`.
  - Created isolated virtual environment `.venv/`.
  - Added `.gitignore` (ignores `.venv/`, `.env`, `__pycache__/`, `.pytest_cache/`), `.env.example`, and `check_env.py`.
- **Key Architecture Decisions:**
  1. **Audience `divisions`:** Added `divisions` to extracted audience; `groups` is reserved for tags like `scholarship` or `hostel`.
  2. **Multiple dates:** Replaced single `date` with a list of `{date, label}` entries (e.g., `deadline`, `late fee`, `event start`, `event end`); remind for each upcoming one.
  3. **Uncertain audience:** Return `[]` when unsure and flag the notice for staff to check (never silently hide).
  4. **Telegram linking:** Students send `/start` with a one-time code to link their `telegram_chat_id` safely.
  5. **Roadmap order:** Complete Steps 0–8 (pilot) first, then Steps 9–11.
  6. **PII guard:** Before sending text to Gemini, scan for phone numbers and roll numbers, warn the user, and require staff confirmation that no student names are present.
- **Errors Fixed:** None yet.

## Step 1: Local App, Matching Logic, and Tests (2026-12-26)
- **Built:**
  - Added `streamlit` and `pytest` to `requirements.txt` and installed them in `.venv`.
  - Created `matching.py` with rule-based audience matching (`years`, `branches`, `divisions`, `groups`), uncertain-audience fallback, and human-readable match reasons.
  - Created `tests/test_matching.py` for unit testing the matching rules.
  - Created `app.py` (Streamlit UI) with profile switching, personalized feed + match reasons, and a form to post notices with multiple labeled dates.
- **Decisions:**
  - Separated `matching.py` from `app.py` so matching logic is unit-testable now and reusable in FastAPI (Step 6).
- **Errors Fixed:** Fixed indentation in `matches_single_value()` in `matching.py`; all 6 `pytest` unit tests pass.

## Step 2: Gemini AI Extraction, PII Guard, and Staff Confirmation (2026-12-26)
- **Built:**
  - Added `google-genai`, `python-dotenv`, and `pydantic` to `requirements.txt`.
  - Created `pii_guard.py` to scan circular text locally for phone numbers and roll/PRN numbers before any API call.
  - Created `extractor.py` with Pydantic models (`NoticeExtraction`, `NoticeDate`, `NoticeAudience`) and `extract_notice_with_gemini()` reading `GEMINI_API_KEY` and `GEMINI_MODEL` from `.env`.
  - Created `tests/test_extractor.py` for offline PII and schema validation tests.
  - Updated `app.py` with an AI extraction + PII check + staff confirmation draft workflow.
- **Decisions:**
  - Used Gemini structured output (`response_schema=NoticeExtraction`) + Pydantic ISO-date validation so invalid dates/categories are caught immediately.
  - Kept AI output as a draft that staff must review and confirm before publishing.
- **Errors Fixed:**
  - Fixed `KeyError: 'label, date'` in `EXTRACTION_PROMPT.format()` by escaping `{{label, date}}`.
  - `gemini-2.5-flash` returned `404 NOT_FOUND` for new users; updated default `GEMINI_MODEL` to `gemini-3.5-flash-lite` (proving why keeping model names in `.env` matters!).
  - `find_phone_numbers()` implemented and all 11 `pytest` unit tests pass.

## Step 3: Local PDF Text Extraction (2026-12-26)
- **Built:**
  - Added `pdfplumber` to `requirements.txt` and installed in `.venv`.
  - Created `pdf_reader.py` to extract text from PDFs locally and flag scanned/image-only PDFs.
  - Created `tests/test_pdf_reader.py` with an in-memory PDF test fixture.
  - Updated `app.py` with a PDF uploader that feeds extracted text into the PII guard + Gemini flow.
- **Decisions:**
  - Scanned PDFs with `< 20` characters of selectable text show a warning for manual entry in the pilot (OCR deferred to V2).
- **Errors Fixed:** Implemented `is_likely_scanned()` in `pdf_reader.py`; all 14 `pytest` unit tests pass.

## Step 4: Extraction Evaluation Harness (2026-12-26)
- **Built:**
  - Created `data/dev_notices.json` (3 starter labelled notices) and `data/test_notices.json` (empty held-out test set).
  - Created `evaluate.py` to compute date accuracy, audience accuracy, and `wrongly_hidden` count, with PII-checked live Gemini evaluation and rate-limit delay.
  - Created `tests/test_evaluate.py` for offline scoring unit tests.
- **Decisions:**
  - Keep `data/test_notices.json` untouched until Step 8 final evaluation.
  - Track `wrongly_hidden` separately from exact audience match because hiding a required notice is far worse than showing it to extra students.
- **Errors Fixed:** Implemented `is_wrongly_hidden()` in `evaluate.py`; all 18 `pytest` unit tests pass.

## Step 5: Supabase Database, Login, and Row Level Security (2026-12-26)
- **Built:**
  - Added `supabase` to `requirements.txt` and installed in `.venv`.
  - Created `supabase_schema.sql` with `students`, `staff`, `notices`, and `student_notice` tables + RLS policies.
  - Created `db.py` for Supabase Auth, student profile CRUD, notice CRUD, and `mark_notice_done`.
  - Created `tests/test_db.py` with a mock Supabase client for offline testing.
  - Updated `app.py` with login/signup, persistent student profile + account deletion, and approved-staff gating for publishing.
- **Decisions:**
  - Enforced access control in Postgres via RLS (`auth.uid() = id` for students; `staff.approved = true` for publishing) rather than trusting client-side checks alone.
- **Errors Fixed:** Implemented `is_approved_staff()` in `db.py`; all 20 `pytest` unit tests pass and Supabase client connects using `.env`.

## Step 6: FastAPI Backend (2026-12-26)
- **Built:**
  - Added `fastapi` to `requirements.txt` and installed in `.venv`.
  - Created `api.py` with `/health`, `/extract` (PII-guarded), `/feed`, and `/notices/{notice_id}/done`.
  - Created `tests/test_api.py` using FastAPI `TestClient` with mocked Gemini/Supabase calls.
- **Decisions:**
  - Reused `matching.py`, `pii_guard.py`, `extractor.py`, and `db.py` directly inside FastAPI instead of duplicating logic.
- **Errors Fixed:** Implemented `extract_bearer_token()` in `api.py`; all 25 `pytest` unit tests pass.

## Step 7: Telegram Notifications & Scheduled Reminder Job (2026-12-27)
- **Built:**
  - Created `reminders.py` with `Asia/Kolkata` date math, `4/3/1/0`-day triggers, `done` filtering, `reminders_sent` deduplication, and Telegram Bot API helpers.
  - Created `tests/test_reminders.py` for offline reminder & deduplication tests.
  - Created `.github/workflows/daily_reminders.yml` to run `reminders.py` daily at 08:30 AM IST.
  - Updated `app.py` with one-time `/start <code>` Telegram linking in **My Profile**.
- **Decisions:**
  - Used `student_notice.reminders_sent` as an idempotency log so re-running the job never sends duplicate reminders.
  - Used `ZoneInfo("Asia/Kolkata")` so GitHub Actions (UTC) computes Indian calendar days accurately.
- **Errors Fixed:** Implemented `days_until_ist()` in `reminders.py`; all 28 `pytest` unit tests pass. Fixed `SUPABASE_URL` `/rest/v1/` suffix (`PGRST125`) and added explicit `GRANT` statements in `supabase_schema.sql` for `service_role` and `authenticated` (`42501`).

## Quality Polish: Prompt, Case-Insensitive Matching, and Academic UI (2026-12-27)
- **Built:**
  - Added `.streamlit/config.toml` with an academic olive-green & warm parchment theme matching `assets/banner.svg`.
  - Updated `EXTRACTION_PROMPT` in `extractor.py` to map `FY/SY/TY/BTech` -> `[1, 2, 3, 4]` and avoid putting `"students"`/`"staff"` into `groups`.
  - Made `matches_single_value()` case-insensitive in `matching.py` and added `matches_search_query()`.
  - Updated `app.py` with fade-in notice cards, category badges, aligned Search / Category / Hide Done controls.
- **Errors Fixed:** Implemented `matches_search_query()` in `matching.py`; all 30 `pytest` unit tests pass.

## Step 8: Cloud Deployment Config & Final README (2026-12-27)
- **Built:**
  - Created `config.py` (`get_setting`, `missing_required_settings`) supporting both local `.env` and Streamlit Community Cloud `st.secrets`.
  - Created `tests/test_config.py` for offline settings validation.
  - Updated `db.py`, `extractor.py`, and `app.py` to use `get_setting()`.
  - Updated `README.md` with Streamlit Community Cloud deployment steps and evaluation section.
- **Decisions:**
  - Unified `.env` and `st.secrets` behind `config.py` so the same codebase runs locally and on Streamlit Cloud with zero code changes.
- **Errors Fixed:** None.

## Frontend UI Overhaul (2026-12-27)
- **Built:**
  - Added `ui.py` and `assets/theme.css` (animated desk backdrop, academic cards, urgency sorting & summary strip, HTML-escaped notice cards, confetti on completion).
  - Updated `app.py`, `assets/banner.svg`, `requirements.txt` (`streamlit>=1.69`), and added `tests/test_ui.py` (5 UI unit tests).
- **Verified:** All 37 `pytest` tests pass.


