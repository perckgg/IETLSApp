import re


WORD_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)?")


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text or ""))


def split_paragraphs(text: str) -> list[str]:
    chunks = re.split(r"\n\s*\n+", (text or "").strip())
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def estimate_reading_time_minutes(word_count: int, words_per_minute: int = 180) -> int:
    if word_count <= 0:
        return 0
    return max(1, round(word_count / words_per_minute))


def truncate_for_ai(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rsplit(" ", 1)[0].strip()
