"""Tests for the PDF extraction utility."""

from __future__ import annotations

import io

import pytest
from pypdf import PdfWriter
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from backend.src.app.core.errors import AppError
from backend.src.app.utils.pdf_extraction import extract_article_from_pdf


def _build_pdf(pages: list[str], title: str | None = None) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=LETTER)
    if title:
        pdf.setTitle(title)
    width, height = LETTER
    for page_text in pages:
        text_object = pdf.beginText(72, height - 72)
        text_object.setFont("Helvetica", 12)
        for line in page_text.split("\n"):
            text_object.textLine(line)
        pdf.drawText(text_object)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _long_paragraph(prefix: str) -> str:
    base = (
        f"{prefix} Researchers argue that consistent investment can make clean energy more reliable "
        "for households and businesses across many regions of the world. "
        "Policy makers continue debating how to balance economic growth with the long term needs "
        "of the environment and the climate."
    )
    return "\n".join(base[i : i + 70] for i in range(0, len(base), 70))


def test_extract_article_from_pdf_returns_text_and_metadata_title() -> None:
    body = _long_paragraph("Page one introduces a clear thesis about climate policy.") + "\n\n" + _long_paragraph(
        "Page one continues with supporting evidence."
    )
    pdf_bytes = _build_pdf([body], title="Climate Policy Overview")

    extracted = extract_article_from_pdf(pdf_bytes, "climate_policy_overview.pdf")

    assert extracted.title == "Climate Policy Overview"
    assert extracted.source_name == "climate_policy_overview.pdf"
    assert extracted.page_count == 1
    assert "climate policy" in extracted.content.lower()


def test_extract_article_strips_repeating_header_footer() -> None:
    header = "Confidential Draft"
    footer = "Page footer text"
    pages = [
        f"{header}\n{_long_paragraph('First passage about renewable investment.')}\n{footer}",
        f"{header}\n{_long_paragraph('Second passage discussing reliability.')}\n{footer}",
        f"{header}\n{_long_paragraph('Third passage about economic trade offs.')}\n{footer}",
    ]
    pdf_bytes = _build_pdf(pages)

    extracted = extract_article_from_pdf(pdf_bytes, "draft.pdf")

    assert header not in extracted.content
    assert footer not in extracted.content
    assert "renewable investment" in extracted.content.lower()


def test_extract_article_uses_filename_when_no_metadata_title() -> None:
    body = (
        _long_paragraph("A long enough passage about ocean ecosystems and biodiversity research.")
        + "\n\n"
        + _long_paragraph("More material exploring coral reefs and migratory species patterns.")
    )
    pdf_bytes = _build_pdf([body])

    extracted = extract_article_from_pdf(pdf_bytes, "ocean_research.pdf")

    # First non-empty line wins over filename when metadata is empty.
    assert extracted.title
    assert extracted.source_name == "ocean_research.pdf"


def test_extract_article_rejects_short_content() -> None:
    pdf_bytes = _build_pdf(["Hello world."])

    with pytest.raises(AppError):
        extract_article_from_pdf(pdf_bytes, "tiny.pdf")


def test_extract_article_rejects_empty_payload() -> None:
    with pytest.raises(AppError):
        extract_article_from_pdf(b"", "empty.pdf")


def test_extract_article_rejects_oversized_payload() -> None:
    oversized = b"%PDF-1.4\n" + b"0" * (16 * 1024 * 1024)
    with pytest.raises(AppError):
        extract_article_from_pdf(oversized, "huge.pdf")


def test_extract_article_rejects_corrupt_pdf() -> None:
    with pytest.raises(AppError):
        extract_article_from_pdf(b"not a real pdf payload", "broken.pdf")


def test_extract_article_rejects_encrypted_pdf() -> None:
    body = _long_paragraph("Encrypted document content about marine biology research.")
    plain = _build_pdf([body])

    writer = PdfWriter(clone_from=io.BytesIO(plain))
    writer.encrypt("secret")
    out = io.BytesIO()
    writer.write(out)

    with pytest.raises(AppError):
        extract_article_from_pdf(out.getvalue(), "locked.pdf")
