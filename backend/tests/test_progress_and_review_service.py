from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from fastapi import HTTPException

from backend.src.app.api.routes_articles import get_job
from backend.src.app.api.routes_progress import progress_summary
from backend.src.app.api.routes_vocabulary import delete_vocabulary, update_vocabulary
from backend.src.app.core.errors import AppError
from backend.src.app.models.vocabulary import VocabularyUpdateRequest
from backend.src.app.services.review_service import ReviewService


USER_ID = "00000000-0000-0000-0000-000000000000"
OTHER_USER_ID = "11111111-1111-1111-1111-111111111111"
ARTICLE_ID = UUID("00000000-0000-0000-0000-000000000001")
JOB_ID = UUID("00000000-0000-0000-0000-000000000002")
VOCAB_ID = UUID("00000000-0000-0000-0000-000000000003")


def _make_vocab_client(rows: list[dict]) -> MagicMock:
    client = MagicMock()
    execute_result = MagicMock()
    execute_result.data = rows
    chain = client.table.return_value.select.return_value.eq.return_value.neq.return_value
    chain.execute.return_value = execute_result
    return client


def test_count_due_today_handles_unreviewed_past_and_future_items() -> None:
    now = datetime.now(UTC)
    past = (now - timedelta(hours=3)).isoformat()
    future = (now + timedelta(days=2)).isoformat()

    vocab_repo = MagicMock()
    vocab_repo.client = _make_vocab_client(
        [
            {"id": "v1", "status": "new", "vocabulary_reviews": []},
            {
                "id": "v2",
                "status": "learning",
                "vocabulary_reviews": [
                    {"reviewed_at": (now - timedelta(days=2)).isoformat(), "next_review_at": future},
                    {"reviewed_at": (now - timedelta(days=1)).isoformat(), "next_review_at": past},
                ],
            },
            {
                "id": "v3",
                "status": "learning",
                "vocabulary_reviews": [
                    {"reviewed_at": now.isoformat(), "next_review_at": future},
                ],
            },
            {
                "id": "v4",
                "status": "learning",
                "vocabulary_reviews": [
                    {"reviewed_at": now.isoformat(), "next_review_at": None},
                ],
            },
        ]
    )
    reviews_repo = MagicMock()

    service = ReviewService(vocab_repo, reviews_repo, user_id=USER_ID)
    assert service.count_due_today() == 3


def test_get_streak_for_user_counts_consecutive_days_and_ignores_bad_dates() -> None:
    now = datetime.now(UTC)
    vocab_repo = MagicMock()
    reviews_repo = MagicMock()
    reviews_repo.list_review_dates_for_user.return_value = [
        now.isoformat(),
        (now - timedelta(days=1)).isoformat(),
        (now - timedelta(days=2)).isoformat(),
        (now - timedelta(days=4)).isoformat(),
        "not-a-valid-date",
    ]

    service = ReviewService(vocab_repo, reviews_repo, user_id=USER_ID)
    assert service.get_streak_for_user(USER_ID) == 3


def test_get_streak_for_user_returns_zero_when_last_review_too_old() -> None:
    old = (datetime.now(UTC) - timedelta(days=3)).isoformat()
    vocab_repo = MagicMock()
    reviews_repo = MagicMock()
    reviews_repo.list_review_dates_for_user.return_value = [old]

    service = ReviewService(vocab_repo, reviews_repo, user_id=USER_ID)
    assert service.get_streak_for_user(USER_ID) == 0


def test_review_answer_rejects_other_users_vocabulary() -> None:
    vocab_repo = MagicMock()
    vocab_repo.get.return_value = {"id": str(VOCAB_ID), "user_id": OTHER_USER_ID}
    reviews_repo = MagicMock()

    service = ReviewService(vocab_repo, reviews_repo, user_id=USER_ID)
    with pytest.raises(AppError):
        service.answer(VOCAB_ID, "good")


def test_progress_summary_aggregates_counts_streak_and_topics() -> None:
    now = datetime.now(UTC)
    articles_repo = MagicMock()
    articles_repo.count.return_value = 4

    vocab_repo = MagicMock()
    vocab_repo.count_by_status.side_effect = [10, 3]
    vocab_repo.list_topics.return_value = ["Environment", "Environment", None, "Technology"]
    vocab_repo.client = _make_vocab_client(
        [
            {"id": "v1", "status": "new", "vocabulary_reviews": []},
            {"id": "v2", "status": "learning", "vocabulary_reviews": []},
        ]
    )

    reviews_repo = MagicMock()
    reviews_repo.list_review_dates_for_user.return_value = [now.isoformat()]

    result = progress_summary(
        article_repository=articles_repo,
        vocab_repository=vocab_repo,
        review_repository=reviews_repo,
        user_id=USER_ID,
    )

    assert result["articles_count"] == 4
    assert result["saved_words_count"] == 10
    assert result["mastered_words_count"] == 3
    assert result["review_due_count"] == 2
    assert result["streak"] == 1
    assert result["topics"][0] == {"topic": "Environment", "count": 2}


def test_get_job_enforces_article_ownership() -> None:
    jobs_repo = MagicMock()
    jobs_repo.get.return_value = {
        "id": str(JOB_ID),
        "article_id": str(ARTICLE_ID),
        "status": "completed",
        "result_json": {"recommended_words": [{"word_or_phrase": "mitigate"}]},
    }
    articles_repo = MagicMock()
    articles_repo.get.return_value = {"id": str(ARTICLE_ID), "user_id": OTHER_USER_ID}

    with pytest.raises(HTTPException) as exc_info:
        get_job(JOB_ID, repo=jobs_repo, article_repository=articles_repo, user_id=USER_ID)
    assert exc_info.value.status_code == 404

    articles_repo.get.return_value = {"id": str(ARTICLE_ID), "user_id": USER_ID}
    job = get_job(JOB_ID, repo=jobs_repo, article_repository=articles_repo, user_id=USER_ID)
    assert job["candidates_count"] == 1


def test_vocabulary_routes_enforce_ownership_and_status_validation() -> None:
    repo = MagicMock()
    repo.get.return_value = {"id": str(VOCAB_ID), "user_id": OTHER_USER_ID}

    with pytest.raises(HTTPException) as update_exc:
        update_vocabulary(VOCAB_ID, VocabularyUpdateRequest(status="mastered"), repo=repo, user_id=USER_ID)
    assert update_exc.value.status_code == 404

    with pytest.raises(HTTPException) as delete_exc:
        delete_vocabulary(VOCAB_ID, repo=repo, user_id=USER_ID)
    assert delete_exc.value.status_code == 404

    repo.get.return_value = {"id": str(VOCAB_ID), "user_id": USER_ID}
    with pytest.raises(HTTPException) as invalid_status_exc:
        update_vocabulary(VOCAB_ID, VocabularyUpdateRequest(status="invalid"), repo=repo, user_id=USER_ID)
    assert invalid_status_exc.value.status_code == 400
