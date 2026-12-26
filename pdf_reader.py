"""Local PDF text extraction for CampusPing using pdfplumber."""

from io import BytesIO
from pathlib import Path
from typing import Union

import pdfplumber


def is_likely_scanned(text: str, min_chars: int = 20) -> bool:
  return len(text.strip()) < min_chars


def extract_text_from_pdf(source: Union[bytes, str, Path]) -> tuple[str, bool]:
    """Extract text from a PDF (bytes or file path).

    Returns (extracted_text, scanned_warning).
    """
    pdf_input = BytesIO(source) if isinstance(source, (bytes, bytearray)) else source
    pages_text: list[str] = []

    with pdfplumber.open(pdf_input) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(page_text.strip())

    full_text = "\n\n".join(pages_text)
    return full_text, is_likely_scanned(full_text)
