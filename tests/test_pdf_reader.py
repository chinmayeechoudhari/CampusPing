"""Unit tests for local PDF text extraction."""

from pdf_reader import extract_text_from_pdf, is_likely_scanned


def make_minimal_pdf(text: str) -> bytes:
    """Build a minimal valid 1-page PDF in memory containing `text`."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n"
        ),
        (
            f"4 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
            + stream
            + b"\nendstream\nendobj\n"
        ),
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(pdf)


def test_is_likely_scanned_short_or_empty():
    assert is_likely_scanned("") is True
    assert is_likely_scanned("   \n  ") is True
    assert is_likely_scanned("Too short") is True


def test_is_likely_scanned_normal_text():
    assert is_likely_scanned("All 3rd year AI&DS students submit exam forms.") is False


def test_extract_text_from_pdf_bytes():
    pdf_bytes = make_minimal_pdf("Exam form deadline is 2027-02-05 for AI&DS")
    text, scanned = extract_text_from_pdf(pdf_bytes)
    assert "Exam form deadline" in text
    assert scanned is False
