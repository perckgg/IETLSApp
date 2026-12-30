from unittest.mock import MagicMock
from uuid import UUID

from fastapi.testclient import TestClient

from backend.src.app.api.deps import articles_repo, highlights_repo
from backend.src.app.main import app


ARTICLE_ID = UUID("00000000-0000-0000-0000-000000000001")
HIGHLIGHT_ID = UUID("00000000-0000-0000-0000-000000000003")
USER_ID = UUID("00000000-0000-0000-0000-000000000000")


def test_create_article_highlight_uses_article_content_slice() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID), "content": "I want to go to school today."}
    mock_highlights = MagicMock()
    mock_highlights.create.return_value = {
        "id": str(HIGHLIGHT_ID),
        "user_id": str(USER_ID),
        "article_id": str(ARTICLE_ID),
        "start_offset": 0,
        "end_offset": 9,
        "selected_text": "I want to",
        "color": "yellow",
        "note": "",
        "created_at": None,
        "updated_at": None,
    }

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[highlights_repo] = lambda: mock_highlights
    try:
        response = TestClient(app).post(
            f"/api/articles/{ARTICLE_ID}/highlights",
            json={
                "start_offset": 0,
                "end_offset": 9,
                "selected_text": "client text ignored",
                "color": " yellow ",
                "note": " ",
            },
        )
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(highlights_repo, None)

    assert response.status_code == 201
    assert response.json()["selected_text"] == "I want to"
    payload = mock_highlights.create.call_args.args[0]
    assert payload["selected_text"] == "I want to"
    assert payload["color"] == "yellow"


def test_create_article_highlight_rejects_range_outside_content() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID), "content": "Short text."}
    mock_highlights = MagicMock()

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[highlights_repo] = lambda: mock_highlights
    try:
        response = TestClient(app).post(
            f"/api/articles/{ARTICLE_ID}/highlights",
            json={"start_offset": 0, "end_offset": 999, "selected_text": "Short text."},
        )
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(highlights_repo, None)

    assert response.status_code == 400
    mock_highlights.create.assert_not_called()


def test_list_article_highlights_for_existing_article() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID)}
    mock_highlights = MagicMock()
    mock_highlights.list.return_value = [
        {
            "id": str(HIGHLIGHT_ID),
            "user_id": str(USER_ID),
            "article_id": str(ARTICLE_ID),
            "start_offset": 0,
            "end_offset": 9,
            "selected_text": "I want to",
            "color": "yellow",
            "note": "",
            "created_at": None,
            "updated_at": None,
        }
    ]

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[highlights_repo] = lambda: mock_highlights
    try:
        response = TestClient(app).get(f"/api/articles/{ARTICLE_ID}/highlights")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(highlights_repo, None)

    assert response.status_code == 200
    assert response.json()[0]["selected_text"] == "I want to"


def test_update_article_highlight_scopes_to_article() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID)}
    mock_highlights = MagicMock()
    mock_highlights.update.return_value = {
        "id": str(HIGHLIGHT_ID),
        "user_id": str(USER_ID),
        "article_id": str(ARTICLE_ID),
        "start_offset": 0,
        "end_offset": 9,
        "selected_text": "I want to",
        "color": "blue",
        "note": "important",
        "created_at": None,
        "updated_at": None,
    }

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[highlights_repo] = lambda: mock_highlights
    try:
        response = TestClient(app).patch(
            f"/api/articles/{ARTICLE_ID}/highlights/{HIGHLIGHT_ID}",
            json={"color": " blue ", "note": " important "},
        )
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(highlights_repo, None)

    assert response.status_code == 200
    mock_highlights.update.assert_called_once_with(str(USER_ID), ARTICLE_ID, HIGHLIGHT_ID, {"color": "blue", "note": "important"})


def test_delete_article_highlight_scopes_to_article() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID)}
    mock_highlights = MagicMock()

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[highlights_repo] = lambda: mock_highlights
    try:
        response = TestClient(app).delete(f"/api/articles/{ARTICLE_ID}/highlights/{HIGHLIGHT_ID}")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(highlights_repo, None)

    assert response.status_code == 204
    mock_highlights.delete.assert_called_once_with(str(USER_ID), ARTICLE_ID, HIGHLIGHT_ID)
