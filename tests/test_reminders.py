"""Offline unit tests for CampusPing reminder scheduling and deduplication."""

from datetime import date

from reminders import compute_due_reminders, days_until_ist


def test_days_until_ist():
    today = date(2027, 2, 2)
    assert days_until_ist("2027-02-05", today) == 3
    assert days_until_ist("2027-02-02", today) == 0
    assert days_until_ist("2027-02-01", today) == -1


def test_compute_due_reminders_triggers_4_3_1_0_and_skips_duplicates():
    student = {"id": "s1", "year": 3, "branch": "AI&DS", "division": "A", "groups": []}
    notices = [
        {
            "id": "n1",
            "title": "Exam Form",
            "category": "Exam",
            "action": "Pay fee",
            "dates": [
                {"label": "deadline", "date": "2027-02-05"},   # 3 days away -> due
                {"label": "late fee", "date": "2027-02-10"},   # 8 days away -> not due
            ],
            "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
            "uncertain_audience": False,
        }
    ]
    today = date(2027, 2, 2)

    due = compute_due_reminders(student, notices, {}, today)
    assert len(due) == 1
    assert due[0]["reminder_key"] == "2027-02-05:deadline:3"

    # Re-running with that key already recorded must send 0 duplicates
    status_sent = {"n1": {"done": False, "reminders_sent": ["2027-02-05:deadline:3"]}}
    assert compute_due_reminders(student, notices, status_sent, today) == []


def test_compute_due_reminders_skips_done_notices():
    student = {"id": "s1", "year": 3, "branch": "AI&DS", "division": "A", "groups": []}
    notices = [
        {
            "id": "n1",
            "title": "Exam Form",
            "category": "Exam",
            "dates": [{"label": "deadline", "date": "2027-02-02"}],
            "audience": {"years": [], "branches": [], "divisions": [], "groups": []},
            "uncertain_audience": False,
        }
    ]
    status_done = {"n1": {"done": True, "reminders_sent": []}}
    assert compute_due_reminders(student, notices, status_done, date(2027, 2, 2)) == []
