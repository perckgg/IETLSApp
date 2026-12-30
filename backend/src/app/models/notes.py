from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ArticleNoteUpsertRequest(BaseModel):
    content: str = Field(default="", max_length=5000)


class ArticleNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    article_id: UUID
    content: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


class VocabularyCandidateNoteUpsertRequest(BaseModel):
    candidate_id: UUID | None = None
    word_or_phrase: str = Field(min_length=1, max_length=200)
    note: str = Field(default="", max_length=1000)


class VocabularyCandidateNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    article_id: UUID
    candidate_id: UUID | None = None
    word_or_phrase: str
    note: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
