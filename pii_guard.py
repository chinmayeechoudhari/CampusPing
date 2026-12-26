"""Local PII guard to warn staff before sending circular text to Gemini."""

import re

ROLL_PATTERN = re.compile(
    r"\b(?:roll(?:\s*no\.?)?|prn|seat(?:\s*no\.?)?|reg(?:istration)?(?:\s*no\.?)?)"
    r"[\s:.\-]*[A-Z0-9]{4,15}\b",
    re.IGNORECASE,
)


def find_phone_numbers(text: str) -> list[str]:
    pattern = r"(?:\+91[\s-]?)?[6-9]\d{9}\b"
    numbers = re.findall(pattern, text)
    return numbers


def find_roll_numbers(text: str) -> list[str]:
    """Return any roll/PRN/seat/registration numbers found in text."""
    return ROLL_PATTERN.findall(text)


def scan_pii(text: str) -> dict[str, list[str]]:
    """Scan circular text for phone numbers and roll numbers."""
    return {
        "phones": find_phone_numbers(text),
        "rolls": find_roll_numbers(text),
    }
