import logging
from typing import Any
from uuid import UUID
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from backend.src.app.core.config import get_settings
from backend.src.app.core.errors import AppError, NotConfiguredError, http_503
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.article_progress_repo import ArticleProgressRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.dictionary_repo import DictionaryRepository
from backend.src.app.db.repositories.highlights_repo import HighlightsRepository
from backend.src.app.db.repositories.notes_repo import NotesRepository
from backend.src.app.db.repositories.profile_repo import ProfileRepository
from backend.src.app.db.repositories.reviews_repo import ReviewsRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.db.supabase_client import get_supabase_service_client

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


def get_client() -> Any:
    try:
        return get_supabase_service_client()
    except NotConfiguredError as exc:
        raise http_503(exc.message) from exc


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    token: str | None = None,
) -> str:
    settings = get_settings()
    
    actual_token = None
    if credentials:
        actual_token = credentials.credentials
    elif token:
        actual_token = token

    if not actual_token:
        raise HTTPException(status_code=401, detail="Authentication required")

    token = actual_token
    if settings.supabase_jwt_secret_is_configured:
        try:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
            user_id = payload.get("sub")
            if not user_id:
                raise HTTPException(status_code=401, detail="Invalid token: missing subject.")
            return str(user_id)
        except jwt.ExpiredSignatureError as exc:
            raise HTTPException(status_code=401, detail="Token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(exc)}") from exc

    try:
        client = get_client()
        user_response = client.auth.get_user(token)
        if not user_response or not user_response.user:
            raise HTTPException(status_code=401, detail="Invalid user session.")
        user_id = str(user_response.user.id)
        logger.debug("Authenticated user_id=%s via Supabase auth", user_id)
        return user_id
    except Exception as exc:
        logger.debug("Authentication failed: %s", exc)
        raise HTTPException(status_code=401, detail=f"Authentication failed: {str(exc)}") from exc


def articles_repo() -> ArticlesRepository:
    return ArticlesRepository(get_client())


def dictionary_repo() -> DictionaryRepository:
    return DictionaryRepository(get_client())


def vocabulary_repo() -> VocabularyRepository:
    return VocabularyRepository(get_client())


def reviews_repo() -> ReviewsRepository:
    return ReviewsRepository(get_client())


def ai_jobs_repo() -> AIJobsRepository:
    return AIJobsRepository(get_client())


def notes_repo() -> NotesRepository:
    return NotesRepository(get_client())


def highlights_repo() -> HighlightsRepository:
    return HighlightsRepository(get_client())


def article_progress_repo() -> ArticleProgressRepository:
    return ArticleProgressRepository(get_client())


def profile_repo() -> ProfileRepository:
    return ProfileRepository(get_client())


def require_teacher(
    user_id: str = Depends(get_current_user_id),
    repo: ProfileRepository = Depends(profile_repo),
) -> str:
    profile = repo.get_or_create(user_id)
    if (profile.get("role") or "student") != "teacher":
        raise HTTPException(status_code=403, detail="Teacher role required.")
    return user_id


def to_http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, NotConfiguredError):
        return http_503(exc.message)
    if isinstance(exc, AppError):
        return HTTPException(status_code=400, detail=exc.message)
    return HTTPException(status_code=500, detail=str(exc))


def get_article_with_ownership(
    article_id: UUID,
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    article = repo.get(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found.")
    if article.get("user_id") and str(article.get("user_id")) != str(user_id):
        if not ProfileRepository(repo.client).is_article_assigned_to_user(article_id, user_id):
            raise HTTPException(status_code=404, detail="Article not found.")
    return article
