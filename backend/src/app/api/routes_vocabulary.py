from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from backend.src.app.api.deps import get_current_user_id, to_http_error, vocabulary_repo
from backend.src.app.core.constants import VOCAB_STATUSES
from backend.src.app.core.errors import http_400, http_404
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.vocabulary import VocabularyRead, VocabularySaveRequest, VocabularyUpdateRequest

router = APIRouter(prefix="/vocabulary", tags=["vocabulary"])


@router.post("/save", response_model=VocabularyRead, status_code=status.HTTP_201_CREATED)
def save_vocabulary(
    request: VocabularySaveRequest,
    repo: VocabularyRepository = Depends(vocabulary_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    payload = request.model_dump(mode="json")
    payload["user_id"] = user_id
    try:
        return repo.save(payload)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("", response_model=list[VocabularyRead])
def list_vocabulary(
    search: str | None = None,
    topic: str | None = None,
    status_filter: str | None = None,
    difficulty: int | None = None,
    source_article_id: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=2000),
    repo: VocabularyRepository = Depends(vocabulary_repo),
    user_id: str = Depends(get_current_user_id),
) -> list[dict]:
    try:
        return repo.list(
            user_id=user_id,
            search=search,
            topic=topic,
            status=status_filter,
            difficulty=difficulty,
            source_article_id=source_article_id,
            skip=skip,
            limit=limit,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.patch("/{vocab_id}", response_model=VocabularyRead)
def update_vocabulary(
    vocab_id: UUID,
    request: VocabularyUpdateRequest,
    repo: VocabularyRepository = Depends(vocabulary_repo),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    vocab = repo.get(vocab_id)
    if not vocab or str(vocab.get("user_id")) != str(user_id):
        raise http_404("Vocabulary item not found.")

    payload = request.model_dump(exclude_unset=True)
    if "status" in payload and payload["status"] not in VOCAB_STATUSES:
        raise http_400("status must be one of: new, learning, mastered")
    try:
        updated = repo.update(vocab_id, payload)
    except Exception as exc:
        raise to_http_error(exc) from exc
    if not updated:
        raise http_404("Vocabulary item not found.")
    return updated


@router.delete("/{vocab_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vocabulary(
    vocab_id: UUID,
    repo: VocabularyRepository = Depends(vocabulary_repo),
    user_id: str = Depends(get_current_user_id),
) -> Response:
    vocab = repo.get(vocab_id)
    if not vocab or str(vocab.get("user_id")) != str(user_id):
        raise http_404("Vocabulary item not found.")
    try:
        repo.delete(vocab_id)
    except Exception as exc:
        raise to_http_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
