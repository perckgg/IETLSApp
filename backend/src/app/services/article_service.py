import asyncio
from uuid import UUID
from urllib.parse import urlparse, urlunparse

import httpx

from backend.src.app.core.config import get_settings
from backend.src.app.core.errors import AppError, ExternalServiceError
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.models.article import ArticleCreate, ArticleURLImport
from backend.src.app.utils.article_extraction import extract_article_from_html
from backend.src.app.utils.pdf_extraction import extract_article_from_pdf
from backend.src.app.utils.text_processing import count_words, estimate_reading_time_minutes, split_paragraphs

_client = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or _client_loop is not current_loop:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 IELTSReadingCoach/1.0"},
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            verify=settings.verify_ssl,
        )
        _client_loop = current_loop
    return _client


class ArticleService:
    def __init__(self, repo: ArticlesRepository, user_id: str | None = None) -> None:
        self.repo = repo
        self.settings = get_settings()
        self.user_id = user_id or self.settings.supabase_default_user_id

    def create_article(self, request: ArticleCreate) -> dict:
        return self._create_from_fields(
            title=request.title,
            content=request.content,
            source_url=str(request.source_url) if request.source_url else None,
            source_name=request.source_name,
            topic=request.topic,
        )

    async def import_from_url(self, request: ArticleURLImport) -> dict:
        source_url = str(request.source_url)
        fetch_url = source_url
        try:
            response, fetch_url = await fetch_article_url(fetch_url)
        except httpx.HTTPError as exc:
            fallback_url = bbc_co_uk_fallback_url(source_url)
            if fallback_url and fallback_url != fetch_url:
                try:
                    response, fetch_url = await fetch_article_url(fallback_url)
                except httpx.HTTPError as fallback_exc:
                    raise ExternalServiceError("Could not fetch this URL. Please check the link and try again.") from fallback_exc
            else:
                raise ExternalServiceError("Could not fetch this URL. Please check the link and try again.") from exc

        extracted = extract_article_from_html(response.text, fetch_url)
        if count_words(extracted.content) < 80:
            raise AppError(
                "Could not extract enough article text from this page. Try another article URL or use manual paste."
            )

        return self._create_from_fields(
            title=extracted.title,
            content=extracted.content,
            source_url=fetch_url,
            source_name=extracted.source_name,
            topic=request.topic,
        )

    def import_from_pdf(
        self,
        file_bytes: bytes,
        filename: str,
        topic: str | None = None,
        title_override: str | None = None,
    ) -> dict:
        import base64
        pdf_base64 = base64.b64encode(file_bytes).decode("utf-8")
        extracted = extract_article_from_pdf(file_bytes, filename)
        title = (title_override or "").strip() or extracted.title
        return self._create_from_fields(
            title=title,
            content=extracted.content,
            source_url=None,
            source_name=extracted.source_name,
            topic=topic,
            pdf_base64=pdf_base64,
            pdf_filename=filename,
        )

    def _create_from_fields(
        self,
        title: str,
        content: str,
        source_url: str | None = None,
        source_name: str | None = None,
        topic: str | None = None,
        pdf_base64: str | None = None,
        pdf_filename: str | None = None,
    ) -> dict:
        user_id = self.user_id
        self.repo.ensure_profile(user_id)
        word_count = count_words(content)
        payload = {
            "user_id": user_id,
            "title": title.strip(),
            "content": content.strip(),
            "source_url": source_url,
            "source_name": source_name,
            "topic": topic,
            "word_count": word_count,
            "reading_time_minutes": estimate_reading_time_minutes(word_count),
            "pdf_base64": pdf_base64,
            "pdf_filename": pdf_filename,
        }
        return self.repo.create(payload, split_paragraphs(content))

    def list_articles(self, skip: int = 0, limit: int = 50) -> list[dict]:
        return self.repo.list(self.user_id, skip=skip, limit=limit)

    def get_article(self, article_id: UUID) -> dict | None:
        return self.repo.get(article_id)

    def delete_article(self, article_id: UUID) -> None:
        self.repo.delete(article_id)


async def fetch_article_url(url: str) -> tuple[httpx.Response, str]:
    client = _get_client()
    response = await client.get(url)
    response.raise_for_status()
    return response, str(response.url)


def bbc_co_uk_fallback_url(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.netloc.lower() not in {"www.bbc.com", "bbc.com"}:
        return None
    return urlunparse(parsed._replace(netloc="www.bbc.co.uk"))
