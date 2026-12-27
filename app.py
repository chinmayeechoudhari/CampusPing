"""CampusPing: Streamlit app with Supabase Auth, RLS, PDF/AI extraction, and personal feed."""

import secrets

import streamlit as st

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
from reminders import find_chat_id_for_link_code

st.set_page_config(page_title="CampusPing", page_icon="🔔", layout="wide")

st.markdown(
    """
    <style>
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
    }
    .block-container { padding-top: 1.8rem; max-width: 1080px; }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        animation: fadeInUp 0.35s ease-out;
        border-radius: 10px;
        border-left: 4px solid #35402c;
        background-color: #ffffff;
    }
    .cp-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background-color: #eceae0;
        color: #35402c;
        margin-left: 8px;
        vertical-align: middle;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def parse_csv_list(raw: str) -> list[str]:
    """Split a comma-separated string into clean non-empty items."""
    return [item.strip() for item in raw.split(",") if item.strip()]


def render_auth_screen() -> None:
    """Render Login / Sign Up screen using Supabase Auth."""
    st.title("CampusPing")
    st.caption("Sign in with your college email to view your personalised notice feed.")

    tab_login, tab_signup = st.tabs(["Login", "Sign Up"])
    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Login"):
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
            if st.form_submit_button("Create Account"):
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
st.sidebar.header("Account")
st.sidebar.write(f"**Email:** {st.session_state.get('auth_email', '')}")
st.sidebar.write(f"**Role:** {'Approved Staff' if staff_ok else 'Student'}")
if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()

st.title("CampusPing")

tabs = ["My Notice Feed", "My Profile"]
if staff_ok:
    tabs.append("Post a Notice (Staff)")
tab_objects = st.tabs(tabs)

# ---------------- Tab 1: My Notice Feed ----------------
with tab_objects[0]:
    if not profile:
        st.info("Please complete **My Profile** first so we know which notices apply to you.")
    else:
        st.subheader(f"Notices for {profile['name']}")
        notices = list_published_notices(client)
        done_ids = get_done_notice_ids(client, user_id)
        feed = filter_notices_for_student(profile, notices)

        c1, c2, c3 = st.columns([2.2, 1.3, 1])
        with c1:
            search_query = st.text_input("Search notices", placeholder="Search title, action, or evidence...")
        with c2:
            cat_filter = st.selectbox(
                "Category",
                ["All", "Exam", "Holiday", "Fee", "Scholarship", "Placement", "Event", "Library", "Hostel", "Timetable", "Other"],
            )
        with c3:
            st.write("")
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
            st.info("No notices match your current filters.")

        for notice, reason in filtered_feed:
            is_done = notice["id"] in done_ids
            with st.container(border=True):
                title_suffix = " (Done)" if is_done else ""
                st.markdown(
                    f"### {notice['title']}{title_suffix}"
                    f"<span class='cp-badge'>{notice['category']}</span>",
                    unsafe_allow_html=True,
                )
                st.caption(f"Why you received this: {reason}")
                if notice.get("action"):
                    st.write(f"**Action:** {notice['action']}")
                if notice.get("dates"):
                    date_text = " | ".join(
                        f"**{d['label']}**: {d['date']}" for d in notice["dates"]
                    )
                    st.write(date_text)
                if notice.get("evidence"):
                    st.info(f"Evidence: \"{notice['evidence']}\"")

                btn_label = "Mark as Not Done" if is_done else "Mark as Done"
                if st.button(btn_label, key=f"done_{notice['id']}"):
                    mark_notice_done(client, user_id, notice["id"], done=not is_done)
                    st.rerun()

# ---------------- Tab 2: My Profile ----------------
with tab_objects[1]:
    st.subheader("Student Profile")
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
                st.success("Profile saved!")
                st.rerun()

    if profile:
        st.divider()
        st.subheader("Telegram Reminders")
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
                            st.success("Telegram linked!")
                            st.rerun()
                        else:
                            st.warning("No matching `/start` message found yet. Send it to the bot and try again.")

        st.divider()
        if st.button("Delete My Profile Data", type="secondary"):
            delete_student_profile(client, user_id)
            st.success("Profile deleted.")
            st.rerun()

# ---------------- Tab 3: Post a Notice (Approved Staff Only) ----------------
if staff_ok:
    with tab_objects[2]:
        st.subheader("Post a New Notice")
        with st.expander("Upload PDF or Paste Circular for Gemini AI", expanded=True):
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
                            st.success("Draft extracted! Review and confirm below.")
                        except Exception as exc:
                            st.error(f"Extraction failed: {exc}")

        draft = st.session_state.get("draft", {})
        if draft.get("uncertain_audience"):
            st.warning("AI marked the target audience as UNCERTAIN. Please verify before publishing.")

        categories = [
            "Exam", "Holiday", "Fee", "Scholarship", "Placement",
            "Event", "Library", "Hostel", "Timetable", "Other",
        ]
        default_cat = draft.get("category", "Exam")
        cat_index = categories.index(default_cat) if default_cat in categories else 0
        draft_dates = draft.get("dates", [])
        draft_aud = draft.get("audience", {})

        with st.form("post_notice_form", clear_on_submit=True):
            title = st.text_input("Title", value=draft.get("title", ""))
            category = st.selectbox("Category", categories, index=cat_index)
            action = st.text_input("Action (leave empty for a holiday)", value=draft.get("action", ""))
            col1, col2 = st.columns(2)
            with col1:
                date_1 = st.text_input(
                    "Primary Date (YYYY-MM-DD)",
                    value=draft_dates[0]["date"] if len(draft_dates) > 0 else "",
                )
                label_1 = st.text_input(
                    "Primary Date Label",
                    value=draft_dates[0]["label"] if len(draft_dates) > 0 else "deadline",
                )
            with col2:
                date_2 = st.text_input(
                    "Second Date (optional, YYYY-MM-DD)",
                    value=draft_dates[1]["date"] if len(draft_dates) > 1 else "",
                )
                label_2 = st.text_input(
                    "Second Date Label (optional)",
                    value=draft_dates[1]["label"] if len(draft_dates) > 1 else "late fee",
                )

            years = st.multiselect(
                "Target Years (empty = all)",
                [1, 2, 3, 4],
                default=[y for y in draft_aud.get("years", []) if y in [1, 2, 3, 4]],
            )
            branches_raw = st.text_input(
                "Target Branches (comma-separated, empty = all)",
                value=", ".join(draft_aud.get("branches", [])),
            )
            divisions_raw = st.text_input(
                "Target Divisions (comma-separated, empty = all)",
                value=", ".join(draft_aud.get("divisions", [])),
            )
            groups_raw = st.text_input(
                "Target Groups (comma-separated, empty = all)",
                value=", ".join(draft_aud.get("groups", [])),
            )
            uncertain = st.checkbox(
                "Audience uncertain (show to everyone & flag for staff)",
                value=bool(draft.get("uncertain_audience", False)),
            )
            evidence = st.text_area("Evidence line from the circular", value=draft.get("evidence", ""))

            if st.form_submit_button("Publish Notice"):
                if not title.strip():
                    st.error("Please enter a notice title.")
                else:
                    dates = []
                    if date_1.strip():
                        dates.append({"label": label_1.strip() or "date", "date": date_1.strip()})
                    if date_2.strip():
                        dates.append({"label": label_2.strip() or "date", "date": date_2.strip()})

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
                    st.session_state.pop("draft", None)
                    st.success(f"Published '{title.strip()}'!")
                    st.rerun()
