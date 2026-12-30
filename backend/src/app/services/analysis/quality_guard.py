from backend.src.app.core.constants import (
    COHERE_PROVIDER,
    GEMINI_PROVIDER,
    GROQ_PROVIDER,
    HUGGINGFACE_PROVIDER,
    OPENROUTER_PROVIDER,
)
from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
from backend.src.app.services.ai_provider_service import AIProviderService

RICH_GROQ_MODELS = {"llama-3.3-70b-versatile"}


def minimum_candidate_target(word_count: int) -> int:
    """Return minimum expected vocabulary count scaled by article length."""
    if word_count < 300:
        return 8
    if word_count <= 900:
        return 15
    return 25


def maximum_candidate_target(word_count: int) -> int:
    """Return maximum allowed vocabulary count scaled by article length."""
    if word_count < 300:
        return 15
    if word_count <= 900:
        return 30
    return 45


def should_use_budget_analysis(ai_service: AIProviderService) -> bool:
    """Determine whether to use compact chunked analysis for fragile/token-limited providers."""
    if ai_service.provider in {OPENROUTER_PROVIDER, GEMINI_PROVIDER, COHERE_PROVIDER, HUGGINGFACE_PROVIDER}:
        return True
    return ai_service.provider == GROQ_PROVIDER and ai_service.model not in RICH_GROQ_MODELS


def is_low_quality_result(result: ArticleAnalysisResult, word_count: int) -> bool:
    """Check whether an extraction result is too sparse or lacks lexical spread."""
    candidates = result.recommended_words
    if len(candidates) < minimum_candidate_target(word_count):
        return True
    if word_count < 300:
        return False
    return not has_lexical_spread(candidates)


def is_lower_quality(
    candidate_result: ArticleAnalysisResult,
    current_result: ArticleAnalysisResult,
    word_count: int,
) -> bool:
    """Return True when candidate_result is worse than current_result."""
    candidate_count = len(candidate_result.recommended_words)
    current_count = len(current_result.recommended_words)
    if candidate_count < current_count:
        return True
    if is_low_quality_result(candidate_result, word_count) and not is_low_quality_result(current_result, word_count):
        return True
    return False


def has_lexical_spread(candidates: list[VocabularyCandidate]) -> bool:
    """Verify candidates include both verbs and descriptive words."""
    verb_count = 0
    descriptive_count = 0
    for candidate in candidates:
        part_of_speech = (candidate.part_of_speech or "").lower()
        item_type = (candidate.item_type or "").lower()
        value = f"{part_of_speech} {item_type}"
        if "verb" in value:
            verb_count += 1
        if any(label in value for label in ["adjective", "adverb", "participle", "descriptive"]):
            descriptive_count += 1
    return verb_count >= 2 and descriptive_count >= 2
