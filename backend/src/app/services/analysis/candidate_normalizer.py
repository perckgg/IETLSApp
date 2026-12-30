from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate

MEANING_WORD_LIMIT = 22
SENTENCE_WORD_LIMIT = 25
PARAPHRASE_LIMIT = 3
COLLOCATION_LIMIT = 2
EXAMPLE_LIMIT = 1


def normalize_openrouter_analysis(raw: dict) -> ArticleAnalysisResult:
    """Normalize OpenRouter JSON responses, including string-only recommended_words."""
    words = raw.get("recommended_words")
    if isinstance(words, list) and all(isinstance(item, str) for item in words):
        candidates = [
            VocabularyCandidate(
                word_or_phrase=item.strip(),
                lemma=item.strip(),
                priority_score=8,
                reason="Selected by OpenRouter as useful IELTS Reading vocabulary.",
            )
            for item in words
            if item.strip()
        ]
        return ArticleAnalysisResult(
            article_level=raw.get("article_level"),
            estimated_ielts_band=raw.get("estimated_ielts_band"),
            recommended_words=candidates,
        )
    return ArticleAnalysisResult.model_validate(raw)


def normalize_compact_analysis(raw: dict) -> ArticleAnalysisResult:
    """Normalize compact short-key JSON responses into ArticleAnalysisResult."""
    words = raw.get("recommended_words")
    if isinstance(words, list) and all(isinstance(item, str) for item in words):
        return normalize_openrouter_analysis(raw)
    if not isinstance(words, list):
        return ArticleAnalysisResult.model_validate(raw)

    candidates: list[VocabularyCandidate] = []
    for item in words:
        if not isinstance(item, dict):
            continue
        word = item.get("word_or_phrase") or item.get("w")
        if not isinstance(word, str) or not word.strip():
            continue
        candidates.append(
            VocabularyCandidate(
                word_or_phrase=word.strip(),
                lemma=item.get("lemma") or item.get("l") or word.strip(),
                part_of_speech=item.get("part_of_speech") or item.get("pos"),
                cefr_level=item.get("cefr_level") or item.get("lvl"),
                item_type=item.get("item_type") or item.get("type"),
                priority_score=item.get("priority_score") or item.get("p") or 7,
                reason=item.get("reason"),
                ielts_topic=item.get("ielts_topic") or item.get("topic"),
                original_sentence=item.get("original_sentence") or item.get("sent"),
                paragraph_index=item.get("paragraph_index"),
                simple_explanation=item.get("simple_explanation") or item.get("def"),
                collocations=coerce_string_list(item.get("collocations") or item.get("col")),
                example_sentences=coerce_string_list(item.get("example_sentences") or item.get("ex")),
                paraphrases=coerce_string_list(item.get("paraphrases") or item.get("para")),
            )
        )
    return ArticleAnalysisResult(
        article_level=raw.get("article_level"),
        estimated_ielts_band=raw.get("estimated_ielts_band"),
        recommended_words=candidates,
    )


def coerce_string_list(value: object) -> list[str]:
    """Convert list or non-empty string into a cleaned list of strings."""
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def compact_candidate(candidate: VocabularyCandidate) -> VocabularyCandidate:
    """Enforce word-count and item-count limits on a VocabularyCandidate."""
    return candidate.model_copy(
        update={
            "simple_explanation": trim_words(candidate.simple_explanation, MEANING_WORD_LIMIT),
            "original_sentence": trim_words(candidate.original_sentence, SENTENCE_WORD_LIMIT),
            "paraphrases": compact_string_list(candidate.paraphrases, PARAPHRASE_LIMIT),
            "collocations": compact_string_list(candidate.collocations, COLLOCATION_LIMIT),
            "example_sentences": compact_string_list(candidate.example_sentences, EXAMPLE_LIMIT),
        }
    )


def compact_string_list(items: list[str], limit: int) -> list[str]:
    """Trim each item to at most 8 words and cap list length."""
    return [trim_words(item, 8) for item in items if item and item.strip()][:limit]


def trim_words(value: str | None, max_words: int) -> str | None:
    """Truncate a string to max_words words with trailing ellipsis when exceeded."""
    if not value:
        return value
    words = value.strip().split()
    if len(words) <= max_words:
        return value.strip()
    return " ".join(words[:max_words]).rstrip(" ,;:") + "..."


def normalized_candidate_key(candidate: VocabularyCandidate) -> str:
    """Build a normalized deduplication key from lemma or word_or_phrase."""
    value = candidate.lemma or candidate.word_or_phrase
    return " ".join(value.lower().strip().split())
