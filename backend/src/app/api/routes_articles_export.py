from fastapi import APIRouter, Depends, Response

from backend.src.app.api.deps import (
    ai_jobs_repo,
    articles_repo,
    get_article_with_ownership,
)
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.services.export_service import ArticleExportService

router = APIRouter(prefix="/{article_id}", tags=["articles"])


@router.get("/export.pdf")
def export_article_pdf(
    article_repository: ArticlesRepository = Depends(articles_repo),
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> Response:
    try:
        pdf_bytes, filename = ArticleExportService(article_repository, jobs_repository).build_pdf(str(article["id"]))
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as exc:
        from backend.src.app.api.deps import to_http_error
        raise to_http_error(exc) from exc


@router.post("/export/google-drive")
def export_article_google_drive(
    article_repository: ArticlesRepository = Depends(articles_repo),
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    try:
        return ArticleExportService(article_repository, jobs_repository).upload_pdf_to_google_drive(str(article["id"]))
    except Exception as exc:
        from backend.src.app.api.deps import to_http_error
        raise to_http_error(exc) from exc
