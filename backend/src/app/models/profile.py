from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    display_name: str | None = None
    target_band: float = 8.5
    current_band: float | None = None
    daily_word_goal: int = 10
    daily_article_goal: int = 1
    role: Literal["student", "teacher"] = "student"
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=120)
    target_band: float | None = Field(default=None, ge=4.0, le=9.0)
    current_band: float | None = Field(default=None, ge=1.0, le=9.0)
    daily_word_goal: int | None = Field(default=None, ge=1, le=200)
    daily_article_goal: int | None = Field(default=None, ge=1, le=20)


class ArticleAssignRequest(BaseModel):
    student_id: UUID | None = None
    note: str | None = Field(default=None, max_length=500)


class TeacherStudentProgress(BaseModel):
    student_id: UUID
    display_name: str
    target_band: float = 8.5
    current_band: float | None = None
    articles_count: int = 0
    completed_articles_count: int = 0
    saved_words_count: int = 0
    mastered_words_count: int = 0
    streak: int = 0


class HardVocabularyItem(BaseModel):
    word_or_phrase: str
    learners_count: int
    avg_difficulty: float


class TeacherClassSummary(BaseModel):
    total_students: int
    total_assigned_articles: int
    students: list[TeacherStudentProgress]
    hardest_words: list[HardVocabularyItem]
