"""Plain-code notice matching and filtering logic for CampusPing."""

from typing import Any


def matches_single_value(student_value: Any, allowed_values: list[Any]) -> bool:
    if not allowed_values:
        return True
    return student_value in allowed_values 


def matches_groups(student_groups: list[str], allowed_groups: list[str]) -> bool:
    """Return True if allowed_groups is empty or shares at least one group."""
    if not allowed_groups:
        return True
    student_set = {g.strip().lower() for g in student_groups}
    allowed_set = {g.strip().lower() for g in allowed_groups}
    return bool(student_set & allowed_set)


def matches_notice(student: dict[str, Any], notice: dict[str, Any]) -> tuple[bool, str]:
    """Check if a notice applies to a student and explain why.

    Returns (is_match, reason).
    """
    if notice.get("uncertain_audience"):
        return True, "Shown to all (audience marked uncertain for staff review)"

    audience = notice.get("audience", {})
    years = audience.get("years", [])
    branches = audience.get("branches", [])
    divisions = audience.get("divisions", [])
    groups = audience.get("groups", [])

    if not matches_single_value(student.get("year"), years):
        return False, "Year does not match"
    if not matches_single_value(student.get("branch"), branches):
        return False, "Branch does not match"
    if not matches_single_value(student.get("division"), divisions):
        return False, "Division does not match"
    if not matches_groups(student.get("groups", []), groups):
        return False, "Group does not match"

    reasons: list[str] = []
    if years:
        reasons.append(f"Year {student.get('year')}")
    if branches:
        reasons.append(f"Branch {student.get('branch')}")
    if divisions:
        reasons.append(f"Division {student.get('division')}")
    if groups:
        reasons.append("Group match")

    if not reasons:
        return True, "Shown to all (no audience restriction)"
    return True, "Matched: " + ", ".join(reasons)


def filter_notices_for_student(
    student: dict[str, Any], notices: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], str]]:
    """Return [(notice, reason), ...] for all notices matching the student."""
    matched: list[tuple[dict[str, Any], str]] = []
    for notice in notices:
        is_match, reason = matches_notice(student, notice)
        if is_match:
            matched.append((notice, reason))
    return matched
