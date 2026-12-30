from datetime import UTC, date, datetime
from uuid import UUID
from anyio.to_thread import run_sync

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from fastapi.responses import StreamingResponse

from backend.src.app.api import (
    routes_articles_ai,
    routes_articles_export,
    routes_articles_highlights,
    routes_articles_notes,
    routes_articles_progress,
)
from backend.src.app.api.deps import (
    ai_jobs_repo,
    articles_repo,
    get_article_with_ownership,
    get_current_user_id,
    to_http_error,
)
from backend.src.app.core.errors import http_400, http_404
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.profile_repo import ProfileRepository
from backend.src.app.models.ai import AIJobRead
from backend.src.app.models.article import (
    ArticleCreate,
    ArticleListItem,
    ArticleRead,
    ArticleURLImport,
    DiscoveredArticle,
)
from backend.src.app.services.article_discovery_service import ArticleDiscoveryService
from backend.src.app.services.article_service import ArticleService
from backend.src.app.services.audio_service import AudioService

router = APIRouter(prefix="/articles", tags=["articles"])
STALE_ANALYSIS_JOB_SECONDS = 6 * 60


def is_stale_analysis_job(job: dict) -> bool:
    if job.get("status") not in {"pending", "running"}:
        return False
    created_at = job.get("created_at")
    if not created_at:
        return False
    try:
        created = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
    except ValueError:
        return False
    if created.tzinfo is None:
        created = created.replace(tzinfo=UTC)
    return (datetime.now(UTC) - created).total_seconds() > STALE_ANALYSIS_JOB_SECONDS


@router.post("", response_model=ArticleRead, status_code=status.HTTP_201_CREATED)
def create_article(
    request: ArticleCreate,
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        return ArticleService(repo, user_id=user_id).create_article(request)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/import-url", response_model=ArticleRead, status_code=status.HTTP_201_CREATED)
async def import_article_from_url(
    request: ArticleURLImport,
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        return await ArticleService(repo, user_id=user_id).import_from_url(request)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/import-pdf", response_model=ArticleRead, status_code=status.HTTP_201_CREATED)
async def import_article_from_pdf(
    file: UploadFile = File(...),
    topic: str | None = Form(default=None),
    title_override: str | None = Form(default=None),
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    content_type = (file.content_type or "").lower()
    filename = file.filename or "document.pdf"
    if content_type not in {"application/pdf", "application/x-pdf", "application/octet-stream"} and not filename.lower().endswith(".pdf"):
        raise http_400("Only PDF files are supported.")
    if file.size is not None and file.size > 5 * 1024 * 1024:
        raise http_400("File size exceeds the 5MB limit.")
    data = await file.read()
    try:
        return await run_sync(
            ArticleService(repo, user_id=user_id).import_from_pdf,
            data,
            filename,
            topic,
            title_override,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("", response_model=list[ArticleListItem])
def list_articles(
    skip: int = 0,
    limit: int = 50,
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> list[dict]:
    try:
        return ArticleService(repo, user_id=user_id).list_articles(skip=skip, limit=limit)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/assigned", response_model=list[ArticleListItem])
def list_assigned_articles(
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> list[dict]:
    try:
        assigned_ids = ProfileRepository(repo.client).list_assigned_article_ids(user_id)
        if not assigned_ids:
            return []
        articles = repo.list_by_ids(assigned_ids)
        return [art for art in articles if str(art.get("user_id")) != str(user_id)]
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/discover", response_model=list[DiscoveredArticle])
async def discover_articles(
    topic: str = "Environment",
    limit: int = 12,
    from_date: date | None = None,
    to_date: date | None = None,
    repo: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> list[DiscoveredArticle]:
    try:
        imported_articles = ArticleService(repo, user_id=user_id).list_articles()
        return await ArticleDiscoveryService().discover(
            topic,
            limit=limit,
            from_date=from_date,
            to_date=to_date,
            imported_articles=imported_articles,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/jobs/{job_id}", response_model=AIJobRead)
def get_job(
    job_id: UUID,
    repo: AIJobsRepository = Depends(ai_jobs_repo),
    article_repository: ArticlesRepository = Depends(articles_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        job = repo.get(job_id)
    except Exception as exc:
        raise to_http_error(exc) from exc
    if not job:
        raise http_404("AI job not found.")
    if job.get("article_id"):
        article = article_repository.get(job["article_id"])
        if not article:
            raise http_404("AI job not found.")
        if article.get("user_id") and str(article.get("user_id")) != str(user_id):
            if not ProfileRepository(article_repository.client).is_article_assigned_to_user(
                job["article_id"], user_id
            ):
                raise http_404("AI job not found.")
    if is_stale_analysis_job(job):
        job = repo.update(
            job_id,
            {
                "status": "failed",
                "error_message": "Analysis timed out. Try a faster model or run Analyze again.",
                "completed_at": datetime.now(UTC).isoformat(),
            },
        ) or job
    count = len((job.get("result_json") or {}).get("recommended_words", []))
    return {
        "job_id": job["id"],
        "article_id": job.get("article_id"),
        "status": job["status"],
        "candidates_count": count,
        "completed_at": job.get("completed_at"),
        "error_message": job.get("error_message"),
    }


@router.get("/voices", response_model=list[dict[str, str]])
def get_supported_voices() -> list[dict[str, str]]:
    """Get list of supported reading voices for articles."""
    return AudioService.get_supported_voices()


@router.get("/{article_id}/audio")
async def get_article_audio(
    article_id: UUID,
    voice: str = "en-US-AriaNeural",
    speed: float = 1.0,
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> StreamingResponse:
    """Stream article text converted to speech."""
    title = article.get("title") or ""
    content = article.get("content") or ""
    if not content.strip():
        raise http_400("Article has no content to read.")

    # Prepend title with a period for a natural pause
    full_text = f"{title}. \n\n {content}"

    try:
        audio_stream = AudioService().generate_speech_stream(
            text=full_text, voice=voice, speed=speed
        )
        return StreamingResponse(
            audio_stream,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f'inline; filename="article_{article_id}.mp3"',
                "Accept-Ranges": "bytes",
            },
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/{article_id}", response_model=ArticleRead)
def get_article(
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    return article


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article(
    article_id: UUID,
    repo: ArticlesRepository = Depends(articles_repo),
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> Response:
    if article.get("user_id") and str(article.get("user_id")) != str(user_id):
        raise http_404("Article not found.")
    try:
        jobs_repository.delete_for_article(article_id)
        ArticleService(repo, user_id=user_id).delete_article(article_id)
    except Exception as exc:
        raise to_http_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Include sub-routers under /{article_id}
router.include_router(routes_articles_notes.router)
router.include_router(routes_articles_highlights.router)
router.include_router(routes_articles_export.router)
router.include_router(routes_articles_ai.router)
router.include_router(routes_articles_progress.router)
