"""Gemini API structured extraction and Pydantic validation for CampusPing."""

from datetime import date
import os
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, field_validator

ALLOWED_CATEGORIES = Literal[
    "Exam",
    "Holiday",
    "Fee",
    "Scholarship",
    "Placement",
    "Event",
    "Library",
    "Hostel",
    "Timetable",
    "Other",
]


class NoticeDate(BaseModel):
    label: str = Field(
        description="Short label such as deadline, late fee, event start, or event end."
    )
    date: str = Field(description="Date in YYYY-MM-DD format.")

    @field_validator("date")
    @classmethod
    def check_iso_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value


class NoticeAudience(BaseModel):
    years: list[int] = Field(
        default_factory=list,
        description="Target years (1, 2, 3, 4). Empty list means all or unsure.",
    )
    branches: list[str] = Field(
        default_factory=list,
        description="Target branches like AI&DS, CSE, IT. Empty list means all or unsure.",
    )
    divisions: list[str] = Field(
        default_factory=list,
        description="Target divisions like A, B. Empty list means all or unsure.",
    )
    groups: list[str] = Field(
        default_factory=list,
        description="Special groups like scholarship, hostel, placement. Empty if none.",
    )


class NoticeExtraction(BaseModel):
    title: str = Field(description="Short, clear title for the notice.")
    category: ALLOWED_CATEGORIES
    action: str = Field(
        default="",
        description="What the student must do. Empty string for a holiday.",
    )
    dates: list[NoticeDate] = Field(default_factory=list)
    audience: NoticeAudience = Field(default_factory=NoticeAudience)
    uncertain_audience: bool = Field(
        default=False,
        description="True if the circular's target audience is ambiguous or unclear.",
    )
    evidence: str = Field(
        description="Exact sentence or phrase from the circular stating the date and audience."
    )


EXTRACTION_PROMPT = """You extract structured fields from college notices.
Rules:
1. Extract all upcoming dates as a list of {{label, date}} in YYYY-MM-DD format.
2. For audience, extract years (integers 1-4), branches, divisions, and special groups (e.g. scholarship, hostel).
   - Map Indian college year abbreviations: FY/FE -> 1, SY/SE -> 2, TY/TE -> 3, BE/BTech -> 4.
   - Example: "SY/TY/BTech" -> years [2, 3, 4].
3. If a field applies to everyone ("all students", "all branches", "faculty and staff") OR you are unsure, return [] for that field.
   - Never put generic words like "students", "faculty", or "staff" into `groups`.
4. Set uncertain_audience to true if the target audience is ambiguous or unclear so staff can check it.
5. Copy the exact sentence from the notice that states the date and audience into `evidence`.

Notice text:
\"\"\"
{notice_text}
\"\"\"
"""


def parse_extracted_json(raw_json: str) -> NoticeExtraction:
    """Validate raw JSON from Gemini against the NoticeExtraction schema."""
    return NoticeExtraction.model_validate_json(raw_json)


def extract_notice_with_gemini(notice_text: str) -> NoticeExtraction:
    """Call Gemini API using .env settings and return a validated NoticeExtraction."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError("Missing GEMINI_API_KEY in .env file.")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model_name,
        contents=EXTRACTION_PROMPT.format(notice_text=notice_text.strip()),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=NoticeExtraction,
            temperature=0.1,
        ),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response.")
    return parse_extracted_json(response.text)
