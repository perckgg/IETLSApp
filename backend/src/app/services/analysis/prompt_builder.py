from functools import lru_cache
import math
from pathlib import Path

from backend.src.app.services.analysis.candidate_normalizer import (
    COLLOCATION_LIMIT,
    MEANING_WORD_LIMIT,
    PARAPHRASE_LIMIT,
    SENTENCE_WORD_LIMIT,
)

PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "vocabulary_extraction_prompt.md"

OPENROUTER_CHUNK_SYSTEM_PROMPT = (
    "Return one strict JSON object only. No markdown. Keep strings concise. "
    "Escape quotes inside strings."
)
COMPACT_VOCAB_SYSTEM_PROMPT = "Return strict JSON only. Keep every field short. No markdown."


@lru_cache(maxsize=None)
def get_prompt_template() -> str:
    """Load and cache the main vocabulary extraction prompt template."""
    return PROMPT_PATH.read_text(encoding="utf-8")


def openrouter_item_count_label(word_count: int, quality_retry: bool = False) -> str:
    """Return target candidate range string for OpenRouter prompts."""
    if word_count < 300:
        return "8-12" if quality_retry else "8-10"
    if word_count <= 900:
        return "15-20" if quality_retry else "12-16"
    return "25-35" if quality_retry else "20-30"


def openrouter_chunk_item_count_label(word_count: int, chunk_count: int, quality_retry: bool = False) -> str:
    """Scale per-chunk OpenRouter target range across chunk_count chunks."""
    total_label = openrouter_item_count_label(word_count, quality_retry=quality_retry)
    low_text, high_text = total_label.split("-", maxsplit=1)
    low = math.ceil(int(low_text) / max(1, chunk_count))
    high = math.ceil(int(high_text) / max(1, chunk_count))
    if quality_retry:
        low = max(low, 8)
        high = max(high, low + 3)
    else:
        low = max(low, 6)
        high = max(high, low + 2)
    return f"{low}-{high}"


def budget_chunk_item_count_label(word_count: int, chunk_count: int, quality_retry: bool = False) -> str:
    """Scale per-chunk budget target range across chunk_count chunks."""
    if word_count < 300:
        total_low, total_high = (8, 12) if quality_retry else (6, 10)
    elif word_count <= 900:
        total_low, total_high = (12, 18) if quality_retry else (10, 15)
    else:
        total_low, total_high = (18, 28) if quality_retry else (14, 22)
    low = max(4, math.ceil(total_low / max(1, chunk_count)))
    high = max(low + 2, math.ceil(total_high / max(1, chunk_count)))
    return f"{low}-{high}"


def build_openrouter_chunk_prompt(
    text: str,
    chunk_index: int,
    chunk_count: int,
    quality_retry: bool = False,
    minimal: bool = False,
    item_count_label: str | None = None,
) -> str:
    """Build chunk extraction prompt for OpenRouter models."""
    item_count = item_count_label or ("8-10" if not quality_retry else "10-12")
    if minimal:
        return f"""
Extract the strongest {item_count} IELTS Reading vocabulary items from chunk {chunk_index}/{chunk_count}.
Return minified valid JSON only. recommended_words must be an array of strings, not objects.
Required shape:
{{"article_level":"B2-C1","estimated_ielts_band":7.5,"recommended_words":["word or phrase","word or phrase"]}}

Chunk text:
{text}
""".strip()

    return f"""
Analyze this IELTS Reading article chunk ({chunk_index}/{chunk_count}) and extract the strongest {item_count} vocabulary items.

Rules:
- Include a balanced mix of nouns, verbs/phrasal verbs, adjectives/adverbs/participles, collocations, and signpost phrases when present.
- Prefer B1-C2 items useful for IELTS Reading comprehension.
- Use the lemma for inflected verbs and phrasal verbs.
- Keep every field short; original_sentence can be a short excerpt.
- simple_explanation must be the meaning in this article, max {MEANING_WORD_LIMIT} words.
- original_sentence must preserve article wording, max {SENTENCE_WORD_LIMIT} words.
- paraphrases: max {PARAPHRASE_LIMIT} short IELTS Reading equivalents.
- collocations: max {COLLOCATION_LIMIT} short items.
- Do not generate example_sentences during extraction.
- Do not include newline characters inside JSON string values.
- Return valid JSON only with this exact shape:
{{
  "article_level": "B2-C1",
  "estimated_ielts_band": 7.5,
  "recommended_words": [
    {{
      "word_or_phrase": "string",
      "lemma": "string",
      "part_of_speech": "noun|verb|phrasal verb|adjective|adverb|phrase",
      "cefr_level": "B1|B2|C1|C2",
      "item_type": "topic_word|academic_word|collocation|signpost|phrase|phrasal_verb|descriptive_word|action_verb",
      "priority_score": 8,
      "reason": "short reason",
      "ielts_topic": "short topic",
      "original_sentence": "short excerpt",
      "paragraph_index": 1,
      "simple_explanation": "context meaning, max 22 words",
      "collocations": ["short collocation"],
      "paraphrases": ["short paraphrase"]
    }}
  ]
}}

Chunk text:
{text}
""".strip()


def build_compact_vocab_prompt(
    text: str,
    chunk_index: int,
    chunk_count: int,
    quality_retry: bool = False,
    item_count_label: str | None = None,
) -> str:
    """Build compact short-key extraction prompt for budget providers."""
    item_count = item_count_label or ("8-12" if quality_retry else "6-10")
    correction = (
        "Re-scan carefully. Include verbs/phrasal verbs and adjectives/adverbs when present. "
        if quality_retry
        else ""
    )
    return f"""
Extract {item_count} IELTS Reading vocabulary items from chunk {chunk_index}/{chunk_count}.
{correction}Prefer B1-C2 words/phrases that help comprehension. Include nouns, verbs/phrasal verbs, adjectives, adverbs, and collocations.
Use compact keys to reduce output length.
Hard limits: def max {MEANING_WORD_LIMIT} words, sent max {SENTENCE_WORD_LIMIT} words, para max {PARAPHRASE_LIMIT} items, col max {COLLOCATION_LIMIT} items.
Do not generate examples in this extraction step.
Return minified JSON only with this shape:
{{"article_level":"B2-C1","estimated_ielts_band":7.5,"recommended_words":[{{"w":"term from text","l":"lemma","pos":"noun|verb|phrasal verb|adjective|adverb|phrase","lvl":"B1|B2|C1|C2","type":"topic_word|academic_word|collocation|phrase|phrasal_verb|descriptive_word|action_verb","p":8,"topic":"short topic","def":"context meaning","sent":"short sentence from text","col":["short collocation"],"para":["short paraphrase"]}}]}}

Chunk text:
{text}
""".strip()


def build_terms_only_prompt(
    text: str,
    chunk_index: int,
    chunk_count: int,
    item_count_label: str,
) -> str:
    """Build minimal fallback prompt requesting only term strings."""
    return f"""
Extract {item_count_label} IELTS Reading vocabulary terms from chunk {chunk_index}/{chunk_count}.
Return minified JSON only:
{{"article_level":"B2-C1","estimated_ielts_band":7.5,"recommended_words":["term","term"]}}

Chunk text:
{text}
""".strip()
