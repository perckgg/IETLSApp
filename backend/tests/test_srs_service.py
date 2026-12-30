from datetime import UTC, datetime

from backend.src.app.services.srs_service import calculate_next_review


def test_again_resets_to_tomorrow() -> None:
    now = datetime(2026, 5, 20, tzinfo=UTC)
    interval, ease, next_review = calculate_next_review("again", 10, 2.5, now)
    assert interval == 1
    assert ease == 2.3
    assert next_review.day == 21


def test_easy_increases_interval_and_ease() -> None:
    now = datetime(2026, 5, 20, tzinfo=UTC)
    interval, ease, _ = calculate_next_review("easy", 2, 2.5, now)
    assert interval == 6
    assert ease == 2.65
