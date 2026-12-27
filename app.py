"""CampusPing: Streamlit app with Supabase Auth, RLS, PDF/AI extraction, and personal feed."""

import secrets
from datetime import date

import streamlit as st

import ui

from config import get_setting

from db import (
    create_notice,
    delete_student_profile,
    get_done_notice_ids,
    get_student_profile,
    get_supabase_client,
    is_approved_staff,
    list_published_notices,
    mark_notice_done,
    sign_in,
    sign_up,
    upsert_student_profile,
)
from extractor import extract_notice_with_gemini
from matching import filter_notices_for_student, matches_search_query
from pdf_reader import extract_text_from_pdf
from pii_guard import scan_pii
from reminders import find_chat_id_for_link_code, today_in_ist

st.set_page_config(page_title="CampusPing", page_icon="🔔", layout="wide")

ui.inject_theme()

CATEGORIES = [
    "Exam", "Holiday", "Fee", "Scholarship", "Placement",
    "Event", "Library", "Hostel", "Timetable", "Other",
]


def parse_csv_list(raw: str) -> list[str]:
    """Split a comma-separated string into clean non-empty items."""
    return [item.strip() for item in raw.split(",") if item.strip()]


def flash(message: str, celebrate: bool = False) -> None:
    """Keep a message across st.rerun() so the user actually sees it."""
    st.session_state["flash"] = (message, celebrate)


def show_flash() -> None:
    # The container is always created so later elements keep their position.
    with st.container(key="flash"):
        if "flash" in st.session_state:
            message, celebrate = st.session_state.pop("flash")
            st.toast(message, icon="✅")
            if celebrate:
                ui.confetti()


def render_auth_screen() -> None:
    """Render Login / Sign Up screen using Supabase Auth."""
    hero, form = st.columns([1.35, 1], gap="large")
    with hero:
        ui.login_hero()

    with form, st.container(key="sheet_auth"):
        ui.heading("Open your notice board", "Use your college email.")
        tab_login, tab_signup = st.tabs(["Login", "Sign Up"])
        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Login", width="stretch"):
                    try:
                        res = sign_in(email.strip(), password)
                        st.session_state["auth_user_id"] = res.user.id
                        st.session_state["auth_email"] = res.user.email
                        st.session_state["access_token"] = res.session.access_token
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Login failed: {exc}")

        with tab_signup:
            with st.form("signup_form"):
                email = st.text_input("College Email")
                password = st.text_input("Password (min 6 chars)", type="password")
                if st.form_submit_button("Create Account", width="stretch"):
                    try:
                        sign_up(email.strip(), password)
                        st.success("Account created! Check your email to confirm (or log in if confirmation is off).")
                    except Exception as exc:
                        st.error(f"Sign up failed: {exc}")


if "access_token" not in st.session_state:
    render_auth_screen()
    st.stop()

user_id = st.session_state["auth_user_id"]
token = st.session_state["access_token"]

try:
    client = get_supabase_client(token)
    staff_ok = is_approved_staff(client, user_id)
    profile = get_student_profile(client, user_id)
except NotImplementedError as exc:
    st.error(f"Complete the TODO in db.py first: {exc}")
    st.stop()
except Exception as exc:
    st.error(f"Database error: {exc}")
    if st.button("Logout"):
        st.session_state.clear()
        st.rerun()
    st.stop()

# Sidebar: account & profile
role = "Approved Staff" if staff_ok else "Student"
with st.sidebar:
    st.html(ui.id_card(st.session_state.get("auth_email", ""), role, profile))
    if st.button("Logout", width="stretch"):
        st.session_state.clear()
        st.rerun()

ui.masthead(f"Hello {profile['name']}, here is your board" if profile else "Welcome! Set up your profile to begin")
show_flash()

tabs = ["My Notice Feed", "My Profile"]
if staff_ok:
    tabs.append("Post a Notice (Staff)")
tab_objects = st.tabs(tabs)

# ---------------- Tab 1: My Notice Feed ----------------
with tab_objects[0]:
    if not profile:
        ui.empty_state("Start with your profile", "Open My Profile so we know which notices apply to you.")
    else:
        today = today_in_ist()
        notices = list_published_notices(client)
        done_ids = get_done_notice_ids(client, user_id)
        feed = ui.sort_feed(filter_notices_for_student(profile, notices), done_ids, today)
        ui.progress_summary(ui.summarise(feed, done_ids, today))

        with st.container(key="sheet_filters"):
            c1, c2, c3 = st.columns([2.2, 1.3, 1], vertical_alignment="bottom")
            with c1:
                search_query = st.text_input("Search notices", placeholder="Search title, action, or evidence...")
            with c2:
                cat_filter = st.selectbox("Category", ["All", *CATEGORIES])
            with c3:
                hide_done = st.checkbox("Hide Done", value=False)

        filtered_feed = []
        search_pending = False
        for notice, reason in feed:
            is_done = notice["id"] in done_ids
            if hide_done and is_done:
                continue
            if cat_filter != "All" and notice.get("category") != cat_filter:
                continue
            try:
                if not matches_search_query(notice, search_query):
                    continue
            except NotImplementedError:
                search_pending = True
            filtered_feed.append((notice, reason))

        if search_pending and search_query.strip():
            st.info("Complete the `matches_search_query()` TODO in `matching.py` to enable search.")

        if not filtered_feed:
            ui.empty_state("Nothing pinned here", "No notices match your current filters.")

        for notice, reason in filtered_feed:
            is_done = notice["id"] in done_ids
            state = "done" if is_done else ui.urgency(notice, today)
            with st.container(key=f"note_{state}_{notice['id']}"):
                st.html(ui.notice_card(notice, reason, is_done, today))
                btn_label = "Mark as Not Done" if is_done else "Mark as Done"
                if st.button(btn_label, key=f"done_{notice['id']}"):
                    mark_notice_done(client, user_id, notice["id"], done=not is_done)
                    if is_done:
                        flash("Moved back to your to-do list.")
                    else:
                        flash("Marked as done. Nice work!", celebrate=True)
                    st.rerun()

# ---------------- Tab 2: My Profile ----------------
with tab_objects[1]:
    left, right = st.columns([1.5, 1], gap="large") if profile else (st.container(), None)
    with left, st.container(key="sheet_profile"):
        ui.heading("Student Profile", "These details decide which notices reach you.")
        with st.form("profile_form"):
            name = st.text_input("Full Name", value=profile["name"] if profile else "")
            year = st.selectbox(
                "Year",
                [1, 2, 3, 4],
                index=([1, 2, 3, 4].index(profile["year"]) if profile and profile["year"] in [1, 2, 3, 4] else 2),
            )
            branch = st.text_input("Branch", value=profile["branch"] if profile else "AI&DS")
            division = st.text_input("Division", value=profile["division"] if profile else "A")
            groups_raw = st.text_input(
                "Groups (comma-separated, e.g. scholarship, hostel)",
                value=", ".join(profile.get("groups", [])) if profile else "",
            )
            consent = st.checkbox(
                "I am 18+ and consent to storing my profile for notice matching.",
                value=bool(profile.get("consent_given")) if profile else False,
            )
            if st.form_submit_button("Save Profile"):
                if not name.strip() or not branch.strip():
                    st.error("Name and Branch are required.")
                elif not consent:
                    st.error("Please confirm consent before saving your profile.")
                else:
                    upsert_student_profile(
                        client,
                        {
                            "id": user_id,
                            "name": name.strip(),
                            "year": year,
                            "branch": branch.strip(),
                            "division": division.strip(),
                            "groups": parse_csv_list(groups_raw),
                            "consent_given": True,
                        },
                    )
                    flash("Profile saved!")
                    st.rerun()

    if profile:
        with right:
            with st.container(key="sheet_telegram"):
                ui.heading("Telegram Reminders")
                if profile.get("telegram_chat_id"):
                    st.success("Telegram is linked! You will receive reminders 4, 3, 1, and 0 days before deadlines.")
                else:
                    code = profile.get("telegram_link_code")
                    if not code and st.button("Generate Telegram Link Code"):
                        code = secrets.token_hex(3).upper()
                        upsert_student_profile(client, {**profile, "telegram_link_code": code})
                        st.rerun()

                    if code:
                        st.info(f"Send `/start {code}` to the CampusPing Telegram bot, then click **Verify Link**.")
                        if st.button("Verify Telegram Link"):
                            bot_token = get_setting("TELEGRAM_BOT_TOKEN")
                            if not bot_token or bot_token == "your_telegram_bot_token_here":
                                st.error("Missing TELEGRAM_BOT_TOKEN in .env.")
                            else:
                                chat_id = find_chat_id_for_link_code(bot_token, code)
                                if chat_id:
                                    upsert_student_profile(
                                        client,
                                        {**profile, "telegram_chat_id": chat_id, "telegram_link_code": None},
                                    )
                                    flash("Telegram linked!")
                                    st.rerun()
                                else:
                                    st.warning("No matching `/start` message found yet. Send it to the bot and try again.")

            with st.container(key="sheet_delete"):
                ui.heading("Your data")
                if not st.session_state.get("confirm_delete"):
                    if st.button("Delete My Profile Data", type="secondary"):
                        st.session_state["confirm_delete"] = True
                        st.rerun()
                else:
                    st.warning(
                        "This removes your profile, your Done marks and your Telegram link. "
                        "It cannot be undone."
                    )
                    yes, no = st.columns(2)
                    if yes.button("Yes, delete it", width="stretch"):
                        delete_student_profile(client, user_id)
                        st.session_state.pop("confirm_delete", None)
                        flash("Profile deleted.")
                        st.rerun()
                    if no.button("Keep my data", width="stretch"):
                        st.session_state.pop("confirm_delete", None)
                        st.rerun()

# ---------------- Tab 3: Post a Notice (Approved Staff Only) ----------------
if staff_ok:
    with tab_objects[2]:
        with st.container(key="sheet_circular"):
            ui.heading("1. Add the circular", "Upload a PDF or paste the text, then let Gemini draft the fields.")
            uploaded_pdf = st.file_uploader("Upload a circular PDF (optional)", type=["pdf"])
            if uploaded_pdf is not None:
                pdf_sig = f"{uploaded_pdf.name}:{uploaded_pdf.size}"
                if st.session_state.get("last_pdf_sig") != pdf_sig:
                    pdf_text, is_scanned = extract_text_from_pdf(uploaded_pdf.getvalue())
                    st.session_state["last_pdf_sig"] = pdf_sig
                    st.session_state["raw_circular_text"] = pdf_text
                    st.session_state["pdf_scanned_warning"] = is_scanned

            if st.session_state.get("pdf_scanned_warning"):
                st.warning(
                    "This looks like a scanned/image PDF (very little selectable text). "
                    "Please enter the notice details manually below in the pilot."
                )

            raw_circular = st.text_area(
                "Paste public circular text here (or auto-filled from PDF)",
                key="raw_circular_text",
                height=140,
            )
            if raw_circular.strip():
                pii_hits = scan_pii(raw_circular)
                if pii_hits["phones"] or pii_hits["rolls"]:
                    st.warning(
                        f"PII detected! Phones: {pii_hits['phones']} | "
                        f"Roll/PRN numbers: {pii_hits['rolls']}. Remove personal info first."
                    )

            no_names_confirmed = st.checkbox(
                "I confirm this circular contains NO student names, marks, or private phone numbers."
            )
            if st.button("Extract Draft with Gemini"):
                if not raw_circular.strip():
                    st.error("Please paste circular text first.")
                elif not no_names_confirmed:
                    st.error("Please confirm there are no student names before calling Gemini.")
                else:
                    with st.spinner("Extracting structured fields with Gemini..."):
                        try:
                            extracted = extract_notice_with_gemini(raw_circular)
                            st.session_state.draft = extracted.model_dump()
                            st.session_state["form_n"] = st.session_state.get("form_n", 0) + 1
                            st.success("Draft extracted! Review and confirm below.")
                        except Exception as exc:
                            st.error(f"Extraction failed: {exc}")

        with st.container(key="sheet_publish"):
            ui.heading("2. Review and publish", "Nothing reaches students until you press Publish Notice.")
            draft = st.session_state.get("draft", {})
            if draft.get("uncertain_audience"):
                st.warning("AI marked the target audience as UNCERTAIN. Please verify before publishing.")

            default_cat = draft.get("category", "Exam")
            cat_index = CATEGORIES.index(default_cat) if default_cat in CATEGORIES else 0
            draft_dates = draft.get("dates", [])
            draft_aud = draft.get("audience", {})
            if len(draft_dates) > 2:
                extra = ", ".join(f"{d['label']}: {d['date']}" for d in draft_dates[2:])
                st.warning(f"This form holds two dates. Not included: {extra}")

            # A new number gives a fresh form after each new draft or publish.
            n = st.session_state.get("form_n", 0)
            with st.form(f"post_notice_form_{n}"):
                title = st.text_input("Title", value=draft.get("title", ""), key=f"title_{n}")
                category = st.selectbox("Category", CATEGORIES, index=cat_index, key=f"category_{n}")
                action = st.text_input(
                    "Action (leave empty for a holiday)", value=draft.get("action", ""), key=f"action_{n}"
                )
                col1, col2 = st.columns(2)
                with col1:
                    date_1 = st.date_input(
                        "Primary Date",
                        value=ui.parse_date(draft_dates[0]["date"]) if len(draft_dates) > 0 else None,
                        min_value=date(2000, 1, 1),
                        max_value=date(2100, 12, 31),
                        format="YYYY-MM-DD",
                        key=f"date1_{n}",
                    )
                    label_1 = st.text_input(
                        "Primary Date Label",
                        value=draft_dates[0]["label"] if len(draft_dates) > 0 else "deadline",
                        key=f"label1_{n}",
                    )
                with col2:
                    date_2 = st.date_input(
                        "Second Date (optional)",
                        value=ui.parse_date(draft_dates[1]["date"]) if len(draft_dates) > 1 else None,
                        min_value=date(2000, 1, 1),
                        max_value=date(2100, 12, 31),
                        format="YYYY-MM-DD",
                        key=f"date2_{n}",
                    )
                    label_2 = st.text_input(
                        "Second Date Label (optional)",
                        value=draft_dates[1]["label"] if len(draft_dates) > 1 else "late fee",
                        key=f"label2_{n}",
                    )

                years = st.multiselect(
                    "Target Years (empty = all)",
                    [1, 2, 3, 4],
                    default=[y for y in draft_aud.get("years", []) if y in [1, 2, 3, 4]],
                    key=f"years_{n}",
                )
                branches_raw = st.text_input(
                    "Target Branches (comma-separated, empty = all)",
                    value=", ".join(draft_aud.get("branches", [])),
                    key=f"branches_{n}",
                )
                divisions_raw = st.text_input(
                    "Target Divisions (comma-separated, empty = all)",
                    value=", ".join(draft_aud.get("divisions", [])),
                    key=f"divisions_{n}",
                )
                groups_raw = st.text_input(
                    "Target Groups (comma-separated, empty = all)",
                    value=", ".join(draft_aud.get("groups", [])),
                    key=f"groups_{n}",
                )
                uncertain = st.checkbox(
                    "Audience uncertain (show to everyone & flag for staff)",
                    value=bool(draft.get("uncertain_audience", False)),
                    key=f"uncertain_{n}",
                )
                evidence = st.text_area(
                    "Evidence line from the circular", value=draft.get("evidence", ""), key=f"evidence_{n}"
                )

                if st.form_submit_button("Publish Notice"):
                    if not title.strip():
                        st.error("Please enter a notice title.")
                    else:
                        dates = []
                        if date_1:
                            dates.append({"label": label_1.strip() or "date", "date": date_1.isoformat()})
                        if date_2:
                            dates.append({"label": label_2.strip() or "date", "date": date_2.isoformat()})

                        try:
                            create_notice(
                                client,
                                {
                                    "title": title.strip(),
                                    "category": category,
                                    "action": action.strip(),
                                    "dates": dates,
                                    "audience": {
                                        "years": years,
                                        "branches": parse_csv_list(branches_raw),
                                        "divisions": parse_csv_list(divisions_raw),
                                        "groups": parse_csv_list(groups_raw),
                                    },
                                    "uncertain_audience": uncertain,
                                    "evidence": evidence.strip(),
                                    "status": "published",
                                    "posted_by": user_id,
                                },
                            )
                        except Exception as exc:
                            st.error(f"Publish failed, your entries are still here: {exc}")
                        else:
                            st.session_state.pop("draft", None)
                            st.session_state["form_n"] = n + 1
                            flash(f"Published '{title.strip()}'!", celebrate=True)
                            st.rerun()
