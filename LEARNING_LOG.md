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

