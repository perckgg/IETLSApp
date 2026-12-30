from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class VocabularyCandidate(BaseModel):
    id: UUID | None = None
    article_id: UUID | None = None
    word_or_phrase: str
    lemma: str | None = None
    part_of_speech: str | None = None
    cefr_level: str | None = None
    item_type: str | None = None
    priority_score: int = Field(default=5, ge=1, le=10)
    reason: str | None = None
    ielts_topic: str | None = None
    original_sentence: str | None = None
    paragraph_index: int | None = None
    simple_explanation: str | None = None
    collocations: list[str] = Field(default_factory=list)
    example_sentences: list[str] = Field(default_factory=list)
    paraphrases: list[str] = Field(default_factory=list)
    created_at: datetime | None = None

    @field_validator("priority_score", mode="before")
    @classmethod
    def normalize_priority_score(cls, value: object) -> int:
        try:
            score = round(float(value))
        except (TypeError, ValueError):
            score = 5
        return min(10, max(1, score))


class ArticleAnalysisResult(BaseModel):
    article_level: str | None = None
    estimated_ielts_band: float | None = None
    recommended_words: list[VocabularyCandidate] = Field(default_factory=list)


class AnalyzeArticleResponse(BaseModel):
    job_id: UUID
    article_id: UUID
    status: str
    message: str
    candidates_count: int | None = None


class AIJobRead(BaseModel):
    job_id: UUID
    article_id: UUID | None = None
    status: str
    candidates_count: int | None = None
    completed_at: datetime | None = None
    error_message: str | None = None


class ExplainSentenceRequest(BaseModel):
    sentence: str = Field(min_length=5)
    context: str | None = None


class ExplainVocabularyRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    sentence: str | None = Field(default=None, max_length=2000)
    context: str | None = Field(default=None, max_length=16000)


class GenerateExamplesRequest(BaseModel):
    word_or_phrase: str = Field(min_length=1)
    context: str | None = None


class ParaphraseRequest(BaseModel):
    text: str = Field(min_length=5)
    context: str | None = None


class SimplifyParagraphRequest(BaseModel):
    paragraph: str = Field(min_length=20)


class WritingFeedbackRequest(BaseModel):
    task_type: str = Field(default="Task 2", pattern="^(Task 1|Task 2)$")
    prompt_question: str = Field(default="", max_length=2000)
    essay: str = Field(min_length=30, max_length=12000)


class ComprehensionQuestion(BaseModel):
    id: int
    type: str
    question_text: str
    choices: list[str] = Field(default_factory=list)
    correct_answer: str
    explanation: str
    evidence_quote: str | None = None


class ComprehensionQuestionsResponse(BaseModel):
    questions: list[ComprehensionQuestion] = Field(default_factory=list)
