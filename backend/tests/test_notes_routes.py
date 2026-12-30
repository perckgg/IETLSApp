from unittest.mock import MagicMock
from uuid import UUID

from fastapi.testclient import TestClient

from backend.src.app.api.deps import articles_repo, notes_repo
from backend.src.app.main import app


ARTICLE_ID = UUID("00000000-0000-0000-0000-000000000001")
NOTE_ID = UUID("00000000-0000-0000-0000-000000000002")
USER_ID = UUID("00000000-0000-0000-0000-000000000000")


def test_save_article_note_upserts_for_existing_article() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID)}
    mock_notes = MagicMock()
    mock_notes.upsert_article_note.return_value = {
        "id": str(NOTE_ID),
        "user_id": str(USER_ID),
        "article_id": str(ARTICLE_ID),
        "content": "Main idea note",
        "created_at": None,
        "updated_at": None,
    }

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[notes_repo] = lambda: mock_notes
    try:
        response = TestClient(app).put(f"/api/articles/{ARTICLE_ID}/notes", json={"content": " Main idea note "})
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(notes_repo, None)

    assert response.status_code == 200
    assert response.json()["content"] == "Main idea note"
    mock_notes.upsert_article_note.assert_called_once()


def test_save_candidate_note_upserts_for_word() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID)}
    mock_notes = MagicMock()
    mock_notes.upsert_candidate_note.return_value = {
        "id": str(NOTE_ID),
        "user_id": str(USER_ID),
        "article_id": str(ARTICLE_ID),
        "candidate_id": None,
        "word_or_phrase": "abet",
        "note": "to help a bad action",
        "created_at": None,
        "updated_at": None,
    }

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[notes_repo] = lambda: mock_notes
    try:
        response = TestClient(app).put(
            f"/api/articles/{ARTICLE_ID}/vocabulary-notes",
            json={"word_or_phrase": "abet", "note": "to help a bad action"},
        )
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(notes_repo, None)

    assert response.status_code == 200
    assert response.json()["word_or_phrase"] == "abet"
    assert response.json()["note"] == "to help a bad action"
    mock_notes.upsert_candidate_note.assert_called_once()


def test_article_note_returns_404_for_missing_article() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = None
    mock_notes = MagicMock()

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[notes_repo] = lambda: mock_notes
    try:
        response = TestClient(app).get(f"/api/articles/{ARTICLE_ID}/notes")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(notes_repo, None)

    assert response.status_code == 404
    mock_notes.get_article_note.assert_not_called()
