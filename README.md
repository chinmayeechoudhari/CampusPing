<div align="center">

<img src="./assets/banner.svg" width="100%" alt="CampusPing: the right notice, for the right student, on time" />

<br/>

![Python](https://img.shields.io/badge/Python-3.11-6F8763?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-6F8763?style=flat-square&logo=streamlit&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-6F8763?style=flat-square&logo=fastapi&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-Postgres_+_RLS-6F8763?style=flat-square&logo=supabase&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-structured_output-6F8763?style=flat-square&logo=googlegemini&logoColor=white)
![Status](https://img.shields.io/badge/Status-pre--pilot-B7C4A8?style=flat-square)

[Why](#-why-this-exists) · [How it works](#-how-it-works) · [Features](#-what-it-does) · [Run it](#-run-it-locally) · [Roadmap](#-roadmap) · [Learning log](./LEARNING_LOG.md)

</div>

## 📌 Why this exists

An exam form closes on Friday. The circular about it is a PDF, sent to a group chat, buried under 200 messages.

**CampusPing** turns that circular into a card that says **what** to do, **by when**, and **why you are seeing it**, then reminds you on Telegram before the date.

> **An illustrative card**
>
> ### Exam form submission `Exam`
> *Why you received this: Matched: Year 3, Branch AI&DS*
> **Action:** Submit the exam form
> **deadline:** 2027-01-15
> 💬 *Evidence: "Third year AI&DS students must submit the exam form by 15 January 2027."*

## 🔁 How it works

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#E6EBDD','primaryBorderColor':'#6F8763','primaryTextColor':'#34432F','lineColor':'#9CAF88'}}}%%
flowchart TD
    A[📄 PDF or pasted circular] --> B[🔒 Local PII scan and staff confirmation]
    B --> C[✨ Gemini drafts structured fields]
    C --> D[👩‍🏫 Staff review, edit and publish]
    D --> E[(🗄️ Supabase with Row Level Security)]
    E --> F[🎯 Rule-based matching]
    F --> G[📱 Personal feed]
    F --> H[⏰ Telegram reminders]
```

**The AI only drafts.** A person publishes every notice, and plain Python rules (not a model) decide who sees it.

## ✨ What it does

| For students | For approved staff |
|:--|:--|
| A feed filtered by year, branch, division and groups | Upload a PDF or paste a circular |
| A reason and an evidence line on each card | Get an AI draft, then correct it |
| Mark notices **Done** to stop reminders | A warning when the AI is unsure of the audience |
| Telegram reminders **4, 3, 1 and 0 days** before a date | A warning for scanned PDFs |
| Delete your profile data at any time | A warning for phone or roll/PRN numbers |

## 🛡️ Design choices

- **Unsure means show it.** If the audience is marked uncertain, everyone sees the notice.
- **Explainable by construction.** Matching is deterministic, so the reason on the card is the rule that fired.
- **Access rules live in the database.** Row Level Security limits students to their own data and publishing to approved staff.
- **Wrongly hidden is its own metric.** Missing a notice is worse than seeing an extra one.
- **No duplicate pings.** Sent reminders are recorded, so re-running the daily job skips them.

## 📏 Honest status

| Check | State |
|:--|:--|
| Automated tests | 28 passing |
| Evaluation harness | Built: date accuracy, audience match, wrongly hidden |
| Labelled data | 3 development notices; held-out test set still empty |
| Accuracy numbers | Not published yet |
| Deployment | Not deployed yet |

**Known limits**

- Scanned PDFs need manual entry (no OCR yet).
- The PII scan is pattern-based. It does not detect names and can miss spaced phone numbers, so staff must check.
- In the Streamlit app a PII hit is a warning; the `/extract` API rejects the request.
- `/extract` has no login check yet, so the API should not be exposed publicly.
- Branch and division matching is exact, including capital letters.

## 🚀 Run it locally

You need Python 3.11, a Gemini API key, a Supabase project and a Telegram bot token.

```powershell
git clone https://github.com/chinmayeechoudhari/CampusPing.git
cd CampusPing
python -m venv .venv
.\.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

1. Fill in `.env`. Never commit it.
2. Run `supabase_schema.sql` in the Supabase SQL Editor.
3. To make someone staff, add their user id to the `staff` table with `approved = true`.
4. Start it:

```powershell
streamlit run app.py              # web app
uvicorn api:app --reload          # API, docs at /docs
python reminders.py               # send today's reminders
python -m pytest -v               # tests
python evaluate.py                # live evaluation (calls Gemini)
```

For daily reminders at 8:30 AM IST, add `SUPABASE_URL`, `SUPABASE_SECRET_KEY` and `TELEGRAM_BOT_TOKEN` as GitHub Actions secrets.

<details>
<summary><b>🔌 API endpoints</b></summary>
<br/>

| Method | Path | Login | Purpose |
|:--|:--|:--:|:--|
| GET | `/health` | No | Health check |
| POST | `/extract` | No | PII check and Gemini extraction |
| GET | `/feed` | Yes | Personal feed with match reasons |
| POST | `/notices/{id}/done` | Yes | Mark done or not done |

</details>

<details>
<summary><b>🗂️ Project map</b></summary>
<br/>

| File | Purpose |
|:--|:--|
| `app.py` | Streamlit app: login, feed, profile, staff posting |
| `api.py` | FastAPI backend |
| `matching.py` | Audience rules and match reasons |
| `extractor.py` | Gemini extraction and Pydantic schema |
| `pii_guard.py` | Phone and roll/PRN scan |
| `pdf_reader.py` | Local PDF text extraction |
| `config.py` | Unified `.env` and Streamlit `st.secrets` loader |
| `db.py` | Supabase auth and data helpers |
| `reminders.py` | Reminder engine and Telegram |
| `evaluate.py` | Evaluation harness |
| `supabase_schema.sql` | Tables, RLS policies and grants |
| `tests/` | pytest suite |

</details>

## 🚀 Deploy on Streamlit Community Cloud

1. Push this repo to GitHub (done).
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app** → select `chinmayeechoudhari/CampusPing`, branch `main`, main file `app.py`.
3. In **Advanced settings → Secrets**, paste:
   ```toml
   GEMINI_API_KEY = "your_gemini_api_key"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_KEY = "your_supabase_publishable_key"
   TELEGRAM_BOT_TOKEN = "your_telegram_bot_token"
   ```
4. Click **Deploy** and update Supabase **Authentication → URL Configuration → Site URL** to your live `*.streamlit.app` URL.

## 📊 Evaluation & Pilot Metrics

| Metric | Target | Result (fill after `evaluate.py --dataset data/test_notices.json`) |
|:--|:--|:--|
| Date extraction accuracy | ≥ 90% | *Pending 20-notice held-out test run* |
| Audience accuracy | ≥ 85% | *Pending 20-notice held-out test run* |
| Relevant notices wrongly hidden | 0 | *Pending 20-notice held-out test run* |
| Pilot users | 5+ classmates | *Pending live Streamlit Cloud share* |

## 🗺️ Roadmap

- [x] Matching app and unit tests
- [x] Gemini extraction, PII guard and staff review
- [x] PDF reading and evaluation harness
- [x] Supabase database, login and Row Level Security
- [x] FastAPI backend
- [x] Telegram linking and daily reminders
- [x] Cloud secrets config & deployment guide (`config.py`, `README.md`)
- [ ] Custom classifier, ask-the-notices RAG (`pgvector`), Docker and CI

---

<div align="center">
<sub>Built by <a href="https://github.com/chinmayeechoudhari">Chinmayee Choudhari</a> 🌱</sub>
</div>
