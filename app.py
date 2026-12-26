"""CampusPing Step 1: Local Streamlit app for student profiles, posting, and filtering."""

import streamlit as st

from extractor import extract_notice_with_gemini
from matching import filter_notices_for_student
from pdf_reader import extract_text_from_pdf
from pii_guard import scan_pii

st.set_page_config(page_title="CampusPing (Local Prototype)", layout="wide")


def init_state() -> None:
    """Initialize sample student profiles and sample notices in session state."""
    if "students" not in st.session_state:
        st.session_state.students = [
            {
                "name": "Aarav (3rd Yr AI&DS)",
                "year": 3,
                "branch": "AI&DS",
                "division": "A",
                "groups": ["scholarship"],
            },
            {
                "name": "Diya (2nd Yr CSE)",
                "year": 2,
                "branch": "CSE",
                "division": "B",
                "groups": ["hostel"],
            },
        ]

    if "notices" not in st.session_state:
        st.session_state.notices = [
            {
                "title": "Exam Form Submission",
                "category": "Exam",
                "action": "Fill the exam form and pay the fee.",
                "dates": [
                    {"label": "deadline", "date": "2027-02-05"},
                    {"label": "late fee", "date": "2027-02-10"},
                ],
                "audience": {
                    "years": [3],
                    "branches": ["AI&DS"],
                    "divisions": [],
                    "groups": [],
                },
                "uncertain_audience": False,
                "evidence": "All 3rd year AI&DS students must submit exam forms by 5 Feb 2027.",
            },
            {
                "title": "Hostel Mess Fee Renewal",
                "category": "Hostel",
                "action": "Pay semester mess fee at the hostel office.",
                "dates": [{"label": "deadline", "date": "2027-01-15"}],
                "audience": {
                    "years": [],
                    "branches": [],
                    "divisions": [],
                    "groups": ["hostel"],
                },
                "uncertain_audience": False,
                "evidence": "Hostel residents must clear mess fees before 15 Jan 2027.",
            },
            {
                "title": "Republic Day Flag Hoisting",
                "category": "Holiday",
                "action": "",
                "dates": [{"label": "event start", "date": "2027-01-26"}],
                "audience": {
                    "years": [],
                    "branches": [],
                    "divisions": [],
                    "groups": [],
                },
                "uncertain_audience": False,
                "evidence": "All students and staff are invited at 8:00 AM on the main ground.",
            },
        ]


def parse_csv_list(raw: str) -> list[str]:
    """Split a comma-separated string into clean non-empty items."""
    return [item.strip() for item in raw.split(",") if item.strip()]


init_state()
st.title("CampusPing — Local Prototype (Step 1)")

# Sidebar: switch active student profile
st.sidebar.header("Student Profile")
student_names = [s["name"] for s in st.session_state.students]
selected_name = st.sidebar.selectbox("Viewing feed as:", student_names)
active_student = next(s for s in st.session_state.students if s["name"] == selected_name)

st.sidebar.write(
    f"**Year:** {active_student['year']}  \n"
    f"**Branch:** {active_student['branch']}  \n"
    f"**Division:** {active_student['division']}  \n"
    f"**Groups:** {', '.join(active_student['groups']) or 'None'}"
)

tab_feed, tab_post = st.tabs(["My Notice Feed", "Post a Notice"])

with tab_feed:
    st.subheader(f"Notices for {active_student['name']}")
    try:
        feed = filter_notices_for_student(active_student, st.session_state.notices)
        if not feed:
            st.info("No notices match this student profile yet.")
        for notice, reason in feed:
            with st.container(border=True):
                st.markdown(f"### {notice['title']}  `{notice['category']}`")
                st.caption(f"Why you received this: {reason}")
                if notice["action"]:
                    st.write(f"**Action:** {notice['action']}")
                if notice["dates"]:
                    date_text = " | ".join(
                        f"**{d['label']}**: {d['date']}" for d in notice["dates"]
                    )
                    st.write(date_text)
                if notice["evidence"]:
                    st.info(f"Evidence: \"{notice['evidence']}\"")
    except NotImplementedError as exc:
        st.warning(f"Complete the TODO in matching.py first: {exc}")

with tab_post:
    st.subheader("Post a New Notice")

    with st.expander("Step 2 & 3: Upload PDF or Paste Circular for Gemini AI", expanded=True):
        uploaded_pdf = st.file_uploader("Upload a circular PDF (optional)", type=["pdf"])
        if uploaded_pdf is not None:
            pdf_sig = f"{uploaded_pdf.name}:{uploaded_pdf.size}"
            if st.session_state.get("last_pdf_sig") != pdf_sig:
                try:
                    pdf_text, is_scanned = extract_text_from_pdf(uploaded_pdf.getvalue())
                    st.session_state["last_pdf_sig"] = pdf_sig
                    st.session_state["raw_circular_text"] = pdf_text
                    st.session_state["pdf_scanned_warning"] = is_scanned
                except NotImplementedError as exc:
                    st.info(f"PDF scanned check pending TODO in pdf_reader.py: {exc}")
                except Exception as exc:
                    st.error(f"Could not read PDF: {exc}")

        if st.session_state.get("pdf_scanned_warning"):
            st.warning(
                "This looks like a scanned/image PDF (very little selectable text). "
                "Please enter the notice details manually below in the pilot."
            )

        raw_circular = st.text_area(
            "Paste public circular text here (or auto-filled from PDF)",
            key="raw_circular_text",
            height=140,
            placeholder="All 3rd year AI&DS Div A students must submit exam forms by 2027-02-05...",
        )
        if raw_circular.strip():
            try:
                pii_hits = scan_pii(raw_circular)
                if pii_hits["phones"] or pii_hits["rolls"]:
                    st.warning(
                        f"PII detected! Phones: {pii_hits['phones']} | "
                        f"Roll/PRN numbers: {pii_hits['rolls']}. "
                        "Remove personal info before sending to Gemini."
                    )
            except NotImplementedError as exc:
                st.info(f"Phone check pending TODO in pii_guard.py: {exc}")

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
                        st.success("Draft extracted! Review and confirm the fields below.")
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
        title = st.text_input("Title", value=draft.get("title", ""), placeholder="e.g., Scholarship Renewal")
        category = st.selectbox("Category", categories, index=cat_index)
        action = st.text_input("Action (leave empty for a holiday)", value=draft.get("action", ""))
        col1, col2 = st.columns(2)
        with col1:
            date_1 = st.text_input(
                "Primary Date (YYYY-MM-DD)",
                value=draft_dates[0]["date"] if len(draft_dates) > 0 else "",
                placeholder="2027-02-05",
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
            placeholder="AI&DS, CSE",
        )
        divisions_raw = st.text_input(
            "Target Divisions (comma-separated, empty = all)",
            value=", ".join(draft_aud.get("divisions", [])),
            placeholder="A, B",
        )
        groups_raw = st.text_input(
            "Target Groups (comma-separated, empty = all)",
            value=", ".join(draft_aud.get("groups", [])),
            placeholder="scholarship, hostel",
        )
        uncertain = st.checkbox(
            "Audience uncertain (show to everyone & flag for staff)",
            value=bool(draft.get("uncertain_audience", False)),
        )
        evidence = st.text_area("Evidence line from the circular", value=draft.get("evidence", ""))

        submitted = st.form_submit_button("Publish Notice")
        if submitted:
            if not title.strip():
                st.error("Please enter a notice title.")
            else:
                dates = []
                if date_1.strip():
                    dates.append({"label": label_1.strip() or "date", "date": date_1.strip()})
                if date_2.strip():
                    dates.append({"label": label_2.strip() or "date", "date": date_2.strip()})

                st.session_state.notices.insert(
                    0,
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
                    },
                )
                st.session_state.pop("draft", None)
                st.success(f"Published '{title.strip()}'!")
