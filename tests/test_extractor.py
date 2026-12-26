"""Offline unit tests for PII guard and Pydantic extraction validation."""

import json
import pytest
from pydantic import ValidationError

from extractor import parse_extracted_json
from pii_guard import find_phone_numbers, find_roll_numbers, scan_pii


def test_find_phone_numbers_detects_mobile():
    text = "Contact coordinator on 9876543210 or +91 9123456789."
    phones = find_phone_numbers(text)
    assert "9876543210" in phones
    assert any("9123456789" in p for p in phones)


def test_find_roll_numbers_detects_roll_and_prn():
    text = "Students with Roll No. 231045 and PRN: 2024AI009 must report."
    rolls = find_roll_numbers(text)
    assert len(rolls) == 2


def test_scan_pii_clean_text():
    result = scan_pii("All 3rd year AI&DS students must submit exam forms by 5 Feb 2027.")
    assert result["phones"] == []
    assert result["rolls"] == []


def test_parse_extracted_json_valid():
    sample = {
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
            "divisions": ["A"],
            "groups": [],
        },
        "uncertain_audience": False,
        "evidence": "3rd year AI&DS Div A students must submit by 2027-02-05.",
    }
    parsed = parse_extracted_json(json.dumps(sample))
    assert parsed.title == "Exam Form Submission"
    assert len(parsed.dates) == 2
    assert parsed.audience.divisions == ["A"]


def test_parse_extracted_json_rejects_bad_date():
    bad = {
        "title": "Bad Date Notice",
        "category": "Exam",
        "action": "",
        "dates": [{"label": "deadline", "date": "2027-99-99"}],
        "audience": {"years": [], "branches": [], "divisions": [], "groups": []},
        "uncertain_audience": False,
        "evidence": "Invalid date test.",
    }
    with pytest.raises(ValidationError):
        parse_extracted_json(json.dumps(bad))
