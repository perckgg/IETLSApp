from uuid import UUID
from fastapi import APIRouter, Depends, Response, status

from backend.src.app.api.deps import (
    get_article_with_ownership,
    get_current_user_id,
    notes_repo,
    to_http_error,
)
from backend.src.app.db.repositories.notes_repo import NotesRepository
from backend.src.app.models.notes import (
    ArticleNoteRead,
    ArticleNoteUpsertRequest,
    VocabularyCandidateNoteRead,
    VocabularyCandidateNoteUpsertRequest,
)

router = APIRouter(prefix="/{article_id}", tags=["articles"])


@router.get("/notes", response_model=ArticleNoteRead | None)
def get_article_note(
    notes_repository: NotesRepository = Depends(notes_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict | None:
    try:
        return notes_repository.get_article_note(user_id, UUID(str(article["id"])))
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.put("/notes", response_model=ArticleNoteRead)
def save_article_note(
    request: ArticleNoteUpsertRequest,
    notes_repository: NotesRepository = Depends(notes_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    try:
        return notes_repository.upsert_article_note(
            user_id,
            UUID(str(article["id"])),
            request.content.strip(),
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/vocabulary-notes", response_model=list[VocabularyCandidateNoteRead])
def list_vocabulary_candidate_notes(
    notes_repository: NotesRepository = Depends(notes_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> list[dict]:
    try:
        return notes_repository.list_candidate_notes(user_id, UUID(str(article["id"])))
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.put("/vocabulary-notes", response_model=VocabularyCandidateNoteRead)
def save_vocabulary_candidate_note(
    request: VocabularyCandidateNoteUpsertRequest,
    notes_repository: NotesRepository = Depends(notes_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    try:
        return notes_repository.upsert_candidate_note(
            user_id,
            UUID(str(article["id"])),
            request.word_or_phrase.strip(),
            request.note.strip(),
            request.candidate_id,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.delete("/vocabulary-notes/{word_or_phrase}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vocabulary_candidate_note(
    word_or_phrase: str,
    notes_repository: NotesRepository = Depends(notes_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> Response:
    try:
        notes_repository.delete_candidate_note(
            user_id,
            UUID(str(article["id"])),
            word_or_phrase,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
