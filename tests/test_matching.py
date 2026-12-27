"""Unit tests for CampusPing notice matching logic."""

from matching import (
    filter_notices_for_student,
    matches_notice,
    matches_search_query,
    matches_single_value,
)


def test_matches_single_value_empty_means_all():
    assert matches_single_value(3, []) is True
    assert matches_single_value("AI&DS", []) is True


def test_matches_single_value_specific():
    assert matches_single_value(3, [2, 3]) is True
    assert matches_single_value(1, [2, 3]) is False


def test_exact_audience_match():
    student = {"year": 3, "branch": "AI&DS", "division": "A", "groups": []}
    notice = {
        "title": "Exam form submission",
        "uncertain_audience": False,
        "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
    }
    matched, reason = matches_notice(student, notice)
    assert matched is True
    assert "Year 3" in reason
    assert "Branch AI&DS" in reason


def test_branch_mismatch_is_filtered_out():
    student = {"year": 3, "branch": "CSE", "division": "A", "groups": []}
    notice = {
        "title": "AI&DS Lab Schedule",
        "uncertain_audience": False,
        "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
    }
    matched, _ = matches_notice(student, notice)
    assert matched is False


def test_uncertain_audience_shows_to_everyone():
    student = {"year": 1, "branch": "MECH", "division": "B", "groups": []}
    notice = {
        "title": "General Circular",
        "uncertain_audience": True,
        "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
    }
    matched, reason = matches_notice(student, notice)
    assert matched is True
    assert "uncertain" in reason.lower()


def test_group_match_and_feed_filter():
    student = {"year": 2, "branch": "CSE", "division": "B", "groups": ["hostel"]}
    notices = [
        {
            "title": "Hostel Mess Fee",
            "uncertain_audience": False,
            "audience": {"years": [], "branches": [], "divisions": [], "groups": ["hostel"]},
        },
        {
            "title": "Year 3 Scholarship",
            "uncertain_audience": False,
            "audience": {"years": [3], "branches": [], "divisions": [], "groups": ["scholarship"]},
        },
    ]
    feed = filter_notices_for_student(student, notices)
    assert len(feed) == 1
    assert feed[0][0]["title"] == "Hostel Mess Fee"


def test_case_insensitive_branch_and_division():
    assert matches_single_value("ai&ds", ["AI&DS"]) is True
    assert matches_single_value("a", ["A", "B"]) is True


def test_matches_search_query():
    notice = {
        "title": "Exam Form Submission",
        "action": "Pay fee online",
        "evidence": "All 3rd year AI&DS students must submit.",
    }
    assert matches_search_query(notice, "") is True
    assert matches_search_query(notice, "exam") is True
    assert matches_search_query(notice, "online") is True
    assert matches_search_query(notice, "hostel") is False
