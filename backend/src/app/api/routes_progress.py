from collections import Counter

from fastapi import APIRouter, Depends
from fastapi.params import Depends as DependsParam

from backend.src.app.api.deps import (
    article_progress_repo,
    articles_repo,
    get_current_user_id,
    reviews_repo,
    to_http_error,
    vocabulary_repo,
)
from backend.src.app.db.repositories.article_progress_repo import ArticleProgressRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.reviews_repo import ReviewsRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.progress import ProgressSummary
from backend.src.app.services.review_service import ReviewService

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/summary", response_model=ProgressSummary)
def progress_summary(
    article_repository: ArticlesRepository = Depends(articles_repo),
    vocab_repository: VocabularyRepository = Depends(vocabulary_repo),
    review_repository: ReviewsRepository = Depends(reviews_repo),
    progress_repository: ArticleProgressRepository | None = Depends(article_progress_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        articles_count = article_repository.count(user_id)
        saved_words_count = vocab_repository.count_by_status(user_id)
        mastered_words_count = vocab_repository.count_by_status(user_id, status="mastered")

        service = ReviewService(vocab_repository, review_repository, user_id=user_id)
        review_due_count = service.count_due_today()
        streak, recent_activity = service.get_streak_and_recent_activity(user_id)

        raw_topics = vocab_repository.list_topics(user_id)
        topics = Counter([topic or "Uncategorized" for topic in raw_topics])

        completed_articles_count = 0
        if progress_repository is not None and not isinstance(progress_repository, DependsParam) and hasattr(
            progress_repository, "count_completed"
        ):
            raw_completed = progress_repository.count_completed(user_id)
            if isinstance(raw_completed, int):
                completed_articles_count = raw_completed

        raw_breakdown = vocab_repository.status_breakdown(user_id)
        if isinstance(raw_breakdown, dict) and all(
            isinstance(raw_breakdown.get(k), int) for k in ("new", "learning", "mastered")
        ):
            vocab_breakdown = {
                "new": raw_breakdown["new"],
                "learning": raw_breakdown["learning"],
                "mastered": raw_breakdown["mastered"],
            }
        else:
            vocab_breakdown = {
                "new": max(0, saved_words_count - mastered_words_count),
                "learning": 0,
                "mastered": mastered_words_count,
            }

        return {
            "articles_count": articles_count,
            "saved_words_count": saved_words_count,
            "review_due_count": review_due_count,
            "mastered_words_count": mastered_words_count,
            "streak": streak,
            "topics": [{"topic": topic, "count": count} for topic, count in topics.most_common()],
            "completed_articles_count": completed_articles_count,
            "vocab_breakdown": vocab_breakdown,
            "recent_activity": recent_activity,
        }
    except Exception as exc:
        raise to_http_error(exc) from exc
