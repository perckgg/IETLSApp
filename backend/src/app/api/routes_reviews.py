from uuid import UUID

from fastapi import APIRouter, Depends

from backend.src.app.api.deps import get_current_user_id, reviews_repo, to_http_error, vocabulary_repo
from backend.src.app.core.constants import REVIEW_RATINGS
from backend.src.app.core.errors import http_400
from backend.src.app.db.repositories.reviews_repo import ReviewsRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.review import ReviewAnswerRequest, ReviewAnswerResponse, ReviewQueueItem
from backend.src.app.services.review_service import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/today", response_model=list[ReviewQueueItem])
def due_today(
    vocab_repo: VocabularyRepository = Depends(vocabulary_repo),
    review_repo: ReviewsRepository = Depends(reviews_repo),
    user_id: str = Depends(get_current_user_id),
) -> list[dict]:
    try:
        return ReviewService(vocab_repo, review_repo, user_id=user_id).due_today()
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/{user_vocabulary_id}/answer", response_model=ReviewAnswerResponse)
def answer_review(
    user_vocabulary_id: UUID,
    request: ReviewAnswerRequest,
    vocab_repo: VocabularyRepository = Depends(vocabulary_repo),
    review_repo: ReviewsRepository = Depends(reviews_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    if request.rating not in REVIEW_RATINGS:
        raise http_400("rating must be one of: again, hard, good, easy")
    try:
        review = ReviewService(vocab_repo, review_repo, user_id=user_id).answer(user_vocabulary_id, request.rating)
        return {
            "user_vocabulary_id": user_vocabulary_id,
            "rating": request.rating,
            "interval_days": review["interval_days"],
            "ease_factor": float(review["ease_factor"]),
            "next_review_at": review["next_review_at"],
        }
    except Exception as exc:
        raise to_http_error(exc) from exc
