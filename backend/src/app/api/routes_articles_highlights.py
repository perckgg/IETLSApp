from uuid import UUID
from fastapi import APIRouter, Depends, Response, status

from backend.src.app.api.deps import (
    get_article_with_ownership,
    get_current_user_id,
    highlights_repo,
    to_http_error,
)
from backend.src.app.core.errors import http_400, http_404
from backend.src.app.db.repositories.highlights_repo import HighlightsRepository
from backend.src.app.models.highlights import (
    ArticleHighlightCreateRequest,
    ArticleHighlightRead,
    ArticleHighlightUpdateRequest,
)

router = APIRouter(prefix="/{article_id}", tags=["articles"])


@router.get("/highlights", response_model=list[ArticleHighlightRead])
def list_article_highlights(
    highlights_repository: HighlightsRepository = Depends(highlights_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> list[dict]:
    try:
        return highlights_repository.list(user_id, UUID(str(article["id"])))
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post(
    "/highlights",
    response_model=ArticleHighlightRead,
    status_code=status.HTTP_201_CREATED,
)
def create_article_highlight(
    request: ArticleHighlightCreateRequest,
    highlights_repository: HighlightsRepository = Depends(highlights_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    content = article.get("content") or ""
    if request.end_offset > len(content):
        raise http_400("Highlight range is outside article content.")

    selected_text = content[request.start_offset : request.end_offset]
    if not selected_text.strip():
        raise http_400("Highlight text cannot be blank.")

    try:
        return highlights_repository.create(
            {
                "user_id": user_id,
                "article_id": str(article["id"]),
                "start_offset": request.start_offset,
                "end_offset": request.end_offset,
                "selected_text": selected_text,
                "color": request.color.strip() or "yellow",
                "note": request.note.strip(),
            }
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.patch("/highlights/{highlight_id}", response_model=ArticleHighlightRead)
def update_article_highlight(
    highlight_id: UUID,
    request: ArticleHighlightUpdateRequest,
    highlights_repository: HighlightsRepository = Depends(highlights_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    payload = request.model_dump(exclude_unset=True)
    if "color" in payload and payload["color"] is not None:
        payload["color"] = payload["color"].strip() or "yellow"
    if "note" in payload and payload["note"] is not None:
        payload["note"] = payload["note"].strip()

    try:
        highlight = highlights_repository.update(
            user_id,
            UUID(str(article["id"])),
            highlight_id,
            payload,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc
    if not highlight:
        raise http_404("Highlight not found.")
    return highlight


@router.delete("/highlights/{highlight_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_article_highlight(
    highlight_id: UUID,
    highlights_repository: HighlightsRepository = Depends(highlights_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> Response:
    try:
        highlights_repository.delete(user_id, UUID(str(article["id"])), highlight_id)
    except Exception as exc:
        raise to_http_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
