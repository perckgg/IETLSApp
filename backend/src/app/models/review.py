from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from backend.src.app.models.vocabulary import VocabularyRead


class ReviewAnswerRequest(BaseModel):
    rating: Literal["again", "hard", "good", "easy"]


class ReviewSchedule(BaseModel):
    interval_days: int
    ease_factor: float
    next_review_at: datetime


class ReviewQueueItem(BaseModel):
    vocabulary: VocabularyRead
    latest_interval_days: int = 1
    latest_ease_factor: float = 2.5
    next_review_at: datetime | None = None


class ReviewAnswerResponse(BaseModel):
    user_vocabulary_id: UUID
    rating: Literal["again", "hard", "good", "easy"]
    interval_days: int
    ease_factor: float
    next_review_at: datetime
