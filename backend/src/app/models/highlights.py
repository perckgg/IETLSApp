from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ArticleHighlightCreateRequest(BaseModel):
    start_offset: int = Field(ge=0)
    end_offset: int = Field(gt=0)
    selected_text: str = Field(min_length=1, max_length=2000)
    color: str = Field(default="yellow", max_length=40)
    note: str = Field(default="", max_length=1000)

    @model_validator(mode="after")
    def validate_range(self) -> "ArticleHighlightCreateRequest":
        if self.end_offset <= self.start_offset:
            raise ValueError("end_offset must be greater than start_offset")
        return self


class ArticleHighlightUpdateRequest(BaseModel):
    color: str | None = Field(default=None, max_length=40)
    note: str | None = Field(default=None, max_length=1000)


class ArticleHighlightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    article_id: UUID
    start_offset: int
    end_offset: int
    selected_text: str
    color: str = "yellow"
    note: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None
