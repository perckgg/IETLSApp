from pydantic import BaseModel, Field


class TopicCount(BaseModel):
    topic: str
    count: int


class DailyActivityCount(BaseModel):
    date: str
    reviews_count: int


class VocabStatusBreakdown(BaseModel):
    new: int = 0
    learning: int = 0
    mastered: int = 0


class ProgressSummary(BaseModel):
    articles_count: int
    saved_words_count: int
    review_due_count: int
    mastered_words_count: int
    streak: int
    topics: list[TopicCount]
    completed_articles_count: int = 0
    vocab_breakdown: VocabStatusBreakdown = Field(default_factory=VocabStatusBreakdown)
    recent_activity: list[DailyActivityCount] = Field(default_factory=list)
