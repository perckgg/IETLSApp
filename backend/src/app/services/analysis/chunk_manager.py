from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
from backend.src.app.services.analysis.candidate_normalizer import normalized_candidate_key
from backend.src.app.services.analysis.quality_guard import maximum_candidate_target
from backend.src.app.utils.text_processing import split_paragraphs

OPENROUTER_CHUNK_CHAR_TARGET = 4500
OPENROUTER_CHUNK_CHAR_MAX = 6500
BUDGET_CHUNK_CHAR_TARGET = 3000
BUDGET_CHUNK_CHAR_MAX = 4200
OPENROUTER_MIN_SPLIT_CHARS = 1800


def chunk_article_text(
    text: str,
    target_chars: int = OPENROUTER_CHUNK_CHAR_TARGET,
    max_chars: int = OPENROUTER_CHUNK_CHAR_MAX,
) -> list[str]:
    """Split article text along paragraph boundaries without exceeding max_chars per chunk."""
    paragraphs = split_paragraphs(text)
    if not paragraphs:
        return [text.strip()] if text.strip() else []

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for paragraph in paragraphs:
        paragraph_len = len(paragraph)
        if paragraph_len > max_chars:
            if current:
                chunks.append("\n\n".join(current))
                current = []
                current_len = 0
            chunks.extend(split_long_paragraph(paragraph, max_chars))
            continue
        next_len = current_len + paragraph_len + (2 if current else 0)
        if current and next_len > target_chars:
            chunks.append("\n\n".join(current))
            current = [paragraph]
            current_len = paragraph_len
        else:
            current.append(paragraph)
            current_len = next_len
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def split_long_paragraph(paragraph: str, max_chars: int) -> list[str]:
    """Split an oversized paragraph along sentence boundaries."""
    sentences = [sentence.strip() for sentence in paragraph.replace("\n", " ").split(". ") if sentence.strip()]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        sentence = sentence if sentence.endswith(".") else f"{sentence}."
        if len(sentence) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            for start in range(0, len(sentence), max_chars):
                chunks.append(sentence[start : start + max_chars].strip())
            continue
        if current and len(current) + len(sentence) + 1 > max_chars:
            chunks.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current.strip())
    return chunks


def merge_chunk_results(results: list[ArticleAnalysisResult], word_count: int) -> ArticleAnalysisResult:
    """Deduplicate, rank by priority, and cap merged chunk analysis results."""
    if not results:
        return ArticleAnalysisResult(recommended_words=[])

    seen: set[str] = set()
    merged: list[VocabularyCandidate] = []
    for result in results:
        for candidate in result.recommended_words:
            key = normalized_candidate_key(candidate)
            if not key or key in seen:
                continue
            seen.add(key)
            merged.append(candidate)

    merged.sort(key=lambda candidate: candidate.priority_score, reverse=True)
    merged = merged[: maximum_candidate_target(word_count)]
    first = results[0]
    return ArticleAnalysisResult(
        article_level=first.article_level,
        estimated_ielts_band=first.estimated_ielts_band,
        recommended_words=merged,
    )
