"""CampusPing Step 1: Local Streamlit app for student profiles, posting, and filtering."""

import streamlit as st

from matching import filter_notices_for_student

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
    with st.form("post_notice_form", clear_on_submit=True):
        title = st.text_input("Title", placeholder="e.g., Scholarship Renewal")
        category = st.selectbox(
            "Category",
            ["Exam", "Holiday", "Fee", "Scholarship", "Placement", "Event", "Library", "Hostel", "Timetable", "Other"],
        )
        action = st.text_input("Action (leave empty for a holiday)")
        col1, col2 = st.columns(2)
        with col1:
            date_1 = st.text_input("Primary Date (YYYY-MM-DD)", placeholder="2027-02-05")
            label_1 = st.text_input("Primary Date Label", value="deadline")
        with col2:
            date_2 = st.text_input("Second Date (optional, YYYY-MM-DD)")
            label_2 = st.text_input("Second Date Label (optional)", value="late fee")

        years = st.multiselect("Target Years (empty = all)", [1, 2, 3, 4])
        branches_raw = st.text_input("Target Branches (comma-separated, empty = all)", placeholder="AI&DS, CSE")
        divisions_raw = st.text_input("Target Divisions (comma-separated, empty = all)", placeholder="A, B")
        groups_raw = st.text_input("Target Groups (comma-separated, empty = all)", placeholder="scholarship, hostel")
        uncertain = st.checkbox("Audience uncertain (show to everyone & flag for staff)")
        evidence = st.text_area("Evidence line from the circular")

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
                st.success(f"Published '{title.strip()}'!")
