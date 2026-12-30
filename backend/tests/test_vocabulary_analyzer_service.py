import pytest

from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
from backend.src.app.services.ai_provider_service import TransientAIProviderError
from backend.src.app.services.vocabulary_analyzer_service import (
    OPENROUTER_CHUNK_SYSTEM_PROMPT,
    VocabularyAnalyzerService,
    budget_chunk_item_count_label,
    build_compact_vocab_prompt,
    build_openrouter_chunk_prompt,
    build_terms_only_prompt,
    chunk_article_text,
    compact_candidate,
    has_lexical_spread,
    is_low_quality_result,
    maximum_candidate_target,
    merge_chunk_results,
    minimum_candidate_target,
    normalize_compact_analysis,
    normalize_openrouter_analysis,
    openrouter_chunk_item_count_label,
    openrouter_item_count_label,
    should_use_budget_analysis,
)


def test_minimum_candidate_target_scales_by_article_length() -> None:
    assert minimum_candidate_target(120) == 8
    assert minimum_candidate_target(650) == 15
    assert minimum_candidate_target(1200) == 25


def test_openrouter_item_count_label_scales_by_article_length() -> None:
    assert openrouter_item_count_label(120) == "8-10"
    assert openrouter_item_count_label(650) == "12-16"
    assert openrouter_item_count_label(650, quality_retry=True) == "15-20"
    assert openrouter_item_count_label(1200, quality_retry=True) == "25-35"


def test_openrouter_chunk_item_count_label_keeps_enough_total_items() -> None:
    assert openrouter_chunk_item_count_label(1200, 2) == "10-15"
    assert openrouter_chunk_item_count_label(1200, 3, quality_retry=True) == "9-12"


def test_budget_chunk_item_count_label_caps_fragile_model_output() -> None:
    assert budget_chunk_item_count_label(1200, 2) == "7-11"
    assert budget_chunk_item_count_label(1200, 2, quality_retry=True) == "9-14"


def test_chunk_article_text_keeps_chunks_under_max() -> None:
    text = "\n\n".join(f"Paragraph {index} " + ("useful vocabulary. " * 80) for index in range(8))

    chunks = chunk_article_text(text, target_chars=900, max_chars=1200)

    assert len(chunks) > 1
    assert all(len(chunk) <= 1200 for chunk in chunks)


def test_merge_chunk_results_deduplicates_and_caps_candidates() -> None:
    duplicate = VocabularyCandidate(word_or_phrase="scooped up", lemma="scoop up", priority_score=9)
    duplicate_again = VocabularyCandidate(word_or_phrase="scoop up", lemma="scoop up", priority_score=8)
    extras = [
        VocabularyCandidate(word_or_phrase=f"term {index}", priority_score=5)
        for index in range(60)
    ]
    results = [
        ArticleAnalysisResult(article_level="B2-C1", estimated_ielts_band=7.5, recommended_words=[duplicate]),
        ArticleAnalysisResult(recommended_words=[duplicate_again, *extras]),
    ]

    merged = merge_chunk_results(results, word_count=1200)

    assert len(merged.recommended_words) == maximum_candidate_target(1200)
    assert sum(1 for item in merged.recommended_words if item.lemma == "scoop up") == 1
    assert merged.article_level == "B2-C1"


def test_openrouter_chunk_prompt_uses_compact_json_contract() -> None:
    assert "strict JSON object" in OPENROUTER_CHUNK_SYSTEM_PROMPT
    assert hasattr(VocabularyAnalyzerService, "_run_openrouter_chunk_analysis")


def test_openrouter_minimal_prompt_has_small_required_shape() -> None:
    prompt = build_openrouter_chunk_prompt("Short article text", 1, 1, minimal=True, item_count_label="15-20")

    assert '"recommended_words"' in prompt
    assert "15-20" in prompt
    assert '"word or phrase"' in prompt
    assert "original_sentence" not in prompt
    assert "collocations" not in prompt


def test_normalize_openrouter_analysis_accepts_string_word_list() -> None:
    result = normalize_openrouter_analysis(
        {
            "article_level": "B2-C1",
            "estimated_ielts_band": 7.5,
            "recommended_words": ["soft power", "funding crisis"],
        }
    )

    assert result.article_level == "B2-C1"
    assert [item.word_or_phrase for item in result.recommended_words] == ["soft power", "funding crisis"]
    assert result.recommended_words[0].priority_score == 8


def test_compact_prompt_and_normalizer_keep_details_with_short_keys() -> None:
    prompt = build_compact_vocab_prompt("A passerby scooped up the stunned bird.", 1, 1, item_count_label="4-6")
    assert '"w":"term from text"' in prompt
    assert "original_sentence" not in prompt
    assert '"ex":' not in prompt
    assert "Do not generate examples" in prompt

    result = normalize_compact_analysis(
        {
            "article_level": "B2-C1",
            "estimated_ielts_band": 7.5,
            "recommended_words": [
                {
                    "w": "scooped up",
                    "l": "scoop up",
                    "pos": "phrasal verb",
                    "lvl": "B2",
                    "type": "phrasal_verb",
                    "p": 9,
                    "def": "picked up quickly",
                    "sent": "A passerby scooped up the stunned bird.",
                    "col": ["scoop up debris"],
                    "para": "pick up",
                    "ex": "She scooped up the papers.",
                }
            ],
        }
    )

    candidate = result.recommended_words[0]
    assert candidate.word_or_phrase == "scooped up"
    assert candidate.lemma == "scoop up"
    assert candidate.part_of_speech == "phrasal verb"
    assert candidate.simple_explanation == "picked up quickly"
    assert candidate.paraphrases == ["pick up"]
    assert candidate.example_sentences == ["She scooped up the papers."]


def test_compact_candidate_applies_card_limits() -> None:
    candidate = VocabularyCandidate(
        word_or_phrase="vigilance",
        simple_explanation="careful attention to possible risks in the article, with a slightly negative sense because it harms wellbeing over time",
        original_sentence="I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing and making daily life harder.",
        collocations=["level of vigilance", "excessive vigilance", "constant vigilance"],
        paraphrases=["watchfulness", "alertness", "careful monitoring", "close attention"],
        example_sentences=["Excessive vigilance about health risks can increase stress.", "Another example should be hidden."],
    )

    compact = compact_candidate(candidate)

    assert len(compact.simple_explanation.split()) <= 22
    assert len(compact.original_sentence.split()) <= 25
    assert compact.collocations == ["level of vigilance", "excessive vigilance"]
    assert compact.paraphrases == ["watchfulness", "alertness", "careful monitoring"]
    assert compact.example_sentences == ["Excessive vigilance about health risks can increase stress."]


def test_terms_only_prompt_is_tiny_json_fallback() -> None:
    prompt = build_terms_only_prompt("Short article text", 1, 2, "5-8")

    assert '"recommended_words":["term","term"]' in prompt
    assert "word_or_phrase" not in prompt
    assert "original_sentence" not in prompt


def test_budget_analysis_is_used_for_fragile_providers_and_models() -> None:
    class Service:
        def __init__(self, provider: str, model: str) -> None:
            self.provider = provider
            self.model = model

    assert should_use_budget_analysis(Service("openrouter", "openai/gpt-oss-120b:free"))
    assert should_use_budget_analysis(Service("gemini", "gemini-2.5-flash"))
    assert should_use_budget_analysis(Service("cohere", "command-a-plus-05-2026"))
    assert should_use_budget_analysis(Service("huggingface", "Qwen/Qwen2.5-7B-Instruct-1M:nebius"))
    assert should_use_budget_analysis(Service("groq", "openai/gpt-oss-120b"))
    assert not should_use_budget_analysis(Service("groq", "llama-3.3-70b-versatile"))


@pytest.mark.asyncio
async def test_openrouter_chunk_with_split_retries_smaller_chunks() -> None:
    class FlakyOpenRouter:
        provider = "openrouter"
        model = "openai/gpt-oss-120b:free"

        def __init__(self) -> None:
            self.calls: list[int] = []

        async def complete_json(self, system_prompt: str, user_prompt: str) -> dict:
            self.calls.append(len(user_prompt))
            if len(self.calls) == 1:
                raise TransientAIProviderError("OpenRouter returned 504")
            return {
                "article_level": "B2-C1",
                "estimated_ielts_band": 7.5,
                "recommended_words": ["scooped up"],
            }

    service = VocabularyAnalyzerService(None, None)
    article_text = "\n\n".join(f"Paragraph {index}. " + ("A passerby scooped up the stunned bird. " * 35) for index in range(4))
    fake_service = FlakyOpenRouter()

    results = await service._run_openrouter_chunk_with_split(
        fake_service,
        article_text,
        chunk_index=1,
        chunk_count=1,
        quality_retry=False,
        item_count_label="10-15",
    )

    assert len(fake_service.calls) > 1
    assert [item.word_or_phrase for result in results for item in result.recommended_words] == ["scooped up", "scooped up"]


def test_quality_check_rejects_sparse_gemini_like_result() -> None:
    result = ArticleAnalysisResult(recommended_words=[])

    assert is_low_quality_result(result, word_count=700)


def test_quality_check_requires_verbs_and_descriptive_items() -> None:
    noun_heavy = ArticleAnalysisResult(
        recommended_words=[
            VocabularyCandidate(word_or_phrase=f"term {index}", part_of_speech="noun")
            for index in range(15)
        ]
    )
    balanced_items = [
        VocabularyCandidate(word_or_phrase="passerby", part_of_speech="noun"),
        VocabularyCandidate(word_or_phrase="scooped up", lemma="scoop up", part_of_speech="phrasal verb"),
        VocabularyCandidate(word_or_phrase="stunned", part_of_speech="adjective"),
        VocabularyCandidate(word_or_phrase="broken", part_of_speech="participle adjective"),
        VocabularyCandidate(word_or_phrase="took in", lemma="take in", part_of_speech="phrasal verb"),
    ] + [
        VocabularyCandidate(word_or_phrase=f"term {index}", part_of_speech="noun")
        for index in range(10)
    ]
    balanced = ArticleAnalysisResult(recommended_words=balanced_items)

    assert not has_lexical_spread(noun_heavy.recommended_words)
    assert is_low_quality_result(noun_heavy, word_count=700)
    assert has_lexical_spread(balanced.recommended_words)
    assert not is_low_quality_result(balanced, word_count=700)
