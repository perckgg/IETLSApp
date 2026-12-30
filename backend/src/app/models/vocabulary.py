from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VocabularySaveRequest(BaseModel):
    word_or_phrase: str = Field(min_length=1, max_length=200)
    lemma: str | None = None
    part_of_speech: str | None = None
    definition_en: str | None = None
    definition_vi: str | None = None
    saved_sentence: str | None = None
    source_article_id: UUID | None = None
    ielts_topic: str | None = None
    personal_note: str | None = None
    difficulty: int = Field(default=3, ge=1, le=5)


class VocabularyUpdateRequest(BaseModel):
    status: str | None = None
    personal_note: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=5)
    definition_en: str | None = None
    definition_vi: str | None = None
    saved_sentence: str | None = None
    ielts_topic: str | None = None


class VocabularyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    source_article_id: UUID | None = None
    word_or_phrase: str
    lemma: str | None = None
    part_of_speech: str | None = None
    definition_en: str | None = None
    definition_vi: str | None = None
    saved_sentence: str | None = None
    personal_note: str | None = None
    ielts_topic: str | None = None
    difficulty: int = 3
    status: str = "new"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class VocabularyListFilters(BaseModel):
    search: str | None = None
    topic: str | None = None
    status: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=5)
