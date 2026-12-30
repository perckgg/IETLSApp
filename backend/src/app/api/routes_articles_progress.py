from uuid import UUID

from fastapi import APIRouter, Depends

from backend.src.app.api.deps import (
    article_progress_repo,
    get_article_with_ownership,
    get_current_user_id,
    to_http_error,
)
from backend.src.app.db.repositories.article_progress_repo import ArticleProgressRepository
from backend.src.app.models.article_progress import ArticleProgressRead, ArticleProgressUpsertRequest

router = APIRouter(prefix="/{article_id}", tags=["articles"])


@router.get("/progress", response_model=ArticleProgressRead)
def get_article_progress(
    article_id: UUID,
    repo: ArticleProgressRepository = Depends(article_progress_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    try:
        progress = repo.get(user_id, UUID(str(article["id"])))
        if progress:
            return progress
        return {
            "article_id": article_id,
            "user_id": user_id,
            "progress_percent": 0,
            "time_spent_seconds": 0,
            "completed": False,
        }
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.put("/progress", response_model=ArticleProgressRead)
def upsert_article_progress(
    article_id: UUID,
    request: ArticleProgressUpsertRequest,
    repo: ArticleProgressRepository = Depends(article_progress_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    try:
        return repo.upsert(
            user_id=user_id,
            article_id=UUID(str(article["id"])),
            progress_percent=request.progress_percent,
            additional_seconds=request.time_spent_seconds,
            completed=request.completed,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc
