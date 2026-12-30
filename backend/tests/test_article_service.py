from unittest.mock import MagicMock
from uuid import uuid4

from backend.src.app.models.article import ArticleCreate
from backend.src.app.services.article_service import ArticleService, bbc_co_uk_fallback_url


def test_create_article_calculates_metrics() -> None:
    # Arrange
    mock_repo = MagicMock()
    # Mock create to return a fake article
    mock_repo.create.return_value = {"id": str(uuid4()), "title": "Test Title"}

    service = ArticleService(mock_repo)
    request = ArticleCreate(
        title="Test Title",
        content="This is a test article with enough content to pass the validation rule of fifty characters minimum.",
        topic="Testing",
    )

    # Act
    service.create_article(request)

    # Assert
    # Verify count_words and estimate_reading_time_minutes were used (implicitly via payload)
    args, _ = mock_repo.create.call_args
    payload = args[0]
    assert payload["word_count"] == 17  # Updated word count
    assert payload["reading_time_minutes"] == 1
    assert payload["title"] == "Test Title"
    assert payload["topic"] == "Testing"

    # Verify ensure_profile was called
    mock_repo.ensure_profile.assert_called_once()


def test_bbc_co_uk_fallback_url_rewrites_bbc_dot_com() -> None:
    url = "https://www.bbc.com/news/articles/example?at_medium=RSS"

    assert bbc_co_uk_fallback_url(url) == "https://www.bbc.co.uk/news/articles/example?at_medium=RSS"
    assert bbc_co_uk_fallback_url("https://www.theguardian.com/world") is None
