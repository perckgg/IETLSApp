from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ArticleCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=50)
    source_url: HttpUrl | None = None
    source_name: str | None = Field(default=None, max_length=160)
    topic: str | None = Field(default=None, max_length=120)


class ArticleURLImport(BaseModel):
    source_url: HttpUrl
    topic: str | None = Field(default=None, max_length=120)


class DiscoveredArticle(BaseModel):
    title: str
    url: str
    source_name: str
    published_at: str | None = None
    summary: str | None = None
    is_imported: bool = False
    imported_article_id: UUID | None = None
    is_analyzed: bool = False


class ArticleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    title: str
    content: str
    source_url: str | None = None
    source_name: str | None = None
    topic: str | None = None
    level_label: str | None = None
    estimated_ielts_band: float | None = None
    word_count: int | None = None
    reading_time_minutes: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    pdf_base64: str | None = None
    pdf_filename: str | None = None


class ArticleListItem(BaseModel):
    id: UUID
    title: str
    topic: str | None = None
    source_url: str | None = None
    source_name: str | None = None
    level_label: str | None = None
    estimated_ielts_band: float | None = None
    word_count: int | None = None
    reading_time_minutes: int | None = None
    created_at: datetime | None = None
    candidate_count: int = 0


class ArticleParagraph(BaseModel):
    paragraph_index: int
    content: str
