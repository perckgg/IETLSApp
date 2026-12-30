from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ArticleProgressUpsertRequest(BaseModel):
    progress_percent: int = Field(ge=0, le=100)
    time_spent_seconds: int = Field(default=0, ge=0, le=86400)
    completed: bool | None = None


class ArticleProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    user_id: UUID | None = None
    article_id: UUID
    progress_percent: int = 0
    time_spent_seconds: int = 0
    completed: bool = False
    last_read_at: datetime | None = None
