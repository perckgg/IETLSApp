"""Extract reading-article text from uploaded PDF files."""

from __future__ import annotations

import io
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import PurePath

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from backend.src.app.core.errors import AppError
from backend.src.app.utils.text_processing import count_words

MAX_PDF_BYTES = 15 * 1024 * 1024
MIN_WORD_COUNT = 80
TITLE_MAX_LEN = 300
SOURCE_NAME_MAX_LEN = 160

_WHITESPACE_RE = re.compile(r"[ \t\u00a0]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
# Soft hyphen at end of line plus newline => glue word back together.
_HYPHEN_LINEBREAK_RE = re.compile(r"(\w)-\n(\w)")


@dataclass
class ExtractedPdfArticle:
    title: str
    content: str
    source_name: str | None = None
    page_count: int = 0


def extract_article_from_pdf(file_bytes: bytes, filename: str) -> ExtractedPdfArticle:
    if not file_bytes:
        raise AppError("Uploaded PDF is empty.")
    if len(file_bytes) > MAX_PDF_BYTES:
        raise AppError(
            f"PDF too large ({len(file_bytes) // (1024 * 1024)}MB). Max {MAX_PDF_BYTES // (1024 * 1024)}MB."
        )

    try:
        reader = PdfReader(io.BytesIO(file_bytes))
    except PdfReadError as exc:
        raise AppError("Could not open PDF. The file may be corrupted.") from exc

    if getattr(reader, "is_encrypted", False):
        # Try empty password first; many PDFs are flagged but openable.
        try:
            decrypted = reader.decrypt("")
        except Exception:  # noqa: BLE001 - third-party may raise various errors
            decrypted = 0
        if not decrypted:
            raise AppError("Encrypted PDF is not supported. Please remove the password and try again.")

    pages_text: list[str] = []
    for page in reader.pages:
        try:
            raw = page.extract_text() or ""
        except Exception:  # noqa: BLE001 - skip pages that fail to extract
            raw = ""
        pages_text.append(raw)

    content = _join_pages(pages_text)
    if count_words(content) < MIN_WORD_COUNT:
        raise AppError(
            "Could not extract enough text from this PDF. "
            "It may be a scanned document without a text layer."
        )

    metadata_title = _metadata_title(reader)
    title = _pick_title(metadata_title, content, filename)
    source_name = _source_name_from_filename(filename)

    return ExtractedPdfArticle(
        title=title,
        content=content,
        source_name=source_name,
        page_count=len(reader.pages),
    )


def _join_pages(pages_text: list[str]) -> str:
    cleaned_pages = [_clean_page(page) for page in pages_text]
    cleaned_pages = _strip_repeating_header_footer(cleaned_pages)
    joined = "\n\n".join(page for page in cleaned_pages if page.strip())
    joined = _HYPHEN_LINEBREAK_RE.sub(r"\1\2", joined)
    joined = _MULTI_NEWLINE_RE.sub("\n\n", joined)
    joined = unicodedata.normalize("NFKC", joined)
    return joined.strip()


def _clean_page(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw or "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def _strip_repeating_header_footer(pages: list[str]) -> list[str]:
    if len(pages) < 3:
        return pages

    first_lines: list[str] = []
    last_lines: list[str] = []
    for page in pages:
        lines = [line for line in page.split("\n") if line.strip()]
        if not lines:
            continue
        first_lines.append(lines[0])
        last_lines.append(lines[-1])

    threshold = max(2, len(pages) // 2)
    repeated_headers = {text for text, count in Counter(first_lines).items() if count >= threshold}
    repeated_footers = {text for text, count in Counter(last_lines).items() if count >= threshold}

    if not repeated_headers and not repeated_footers:
        return pages

    cleaned: list[str] = []
    for page in pages:
        lines = page.split("\n")
        if lines and lines[0] in repeated_headers:
            lines = lines[1:]
        if lines and lines[-1] in repeated_footers:
            lines = lines[:-1]
        cleaned.append("\n".join(lines).strip())
    return cleaned


def _metadata_title(reader: PdfReader) -> str | None:
    try:
        meta = reader.metadata
    except Exception:  # noqa: BLE001
        return None
    if not meta:
        return None
    title = getattr(meta, "title", None) or meta.get("/Title") if hasattr(meta, "get") else None
    if isinstance(title, str):
        cleaned = _WHITESPACE_RE.sub(" ", title).strip()
        if cleaned:
            return cleaned[:TITLE_MAX_LEN]
    return None


def _pick_title(metadata_title: str | None, content: str, filename: str) -> str:
    if metadata_title:
        return metadata_title
    for line in content.split("\n"):
        candidate = line.strip()
        if 4 <= len(candidate) <= TITLE_MAX_LEN and len(candidate.split()) <= 30:
            return candidate
    stem = PurePath(filename).stem.strip() or "Imported PDF article"
    return stem[:TITLE_MAX_LEN]


def _source_name_from_filename(filename: str) -> str | None:
    name = PurePath(filename).name.strip()
    if not name:
        return None
    return name[:SOURCE_NAME_MAX_LEN]
