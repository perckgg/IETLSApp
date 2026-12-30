from typing import Literal

from pydantic import BaseModel, Field

CandidateType = Literal[
    "single_word",
    "noun_phrase",
    "collocation",
    "phrasal_verb",
    "idiom",
    "academic_phrase",
]


class Candidate(BaseModel):
    text: str
    normalized_text: str
    lemma: str | None = None
    pos: str | None = None
    candidate_type: CandidateType

    sentence: str
    sentence_index: int = 0
    start_char: int | None = None
    end_char: int | None = None

    article_id: str | None = None
    article_topic: str | None = None

    frequency_in_article: int = 1

    difficulty_score: float = 0
    ielts_usefulness_score: float = 0
    context_importance_score: float = 0
    user_unknown_score: float = 0
    phrase_quality_score: float = 0
    final_priority_score: float = 0

    reason_tags: list[str] = Field(default_factory=list)
