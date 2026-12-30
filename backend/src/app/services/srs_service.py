from datetime import UTC, datetime, timedelta

from backend.src.app.core.constants import REVIEW_RATINGS


def calculate_next_review(
    rating: str,
    previous_interval_days: int = 1,
    ease_factor: float = 2.5,
    now: datetime | None = None,
) -> tuple[int, float, datetime]:
    if rating not in REVIEW_RATINGS:
        raise ValueError("rating must be one of: again, hard, good, easy")

    previous_interval_days = max(1, previous_interval_days)
    now = now or datetime.now(UTC)

    if rating == "again":
        interval = 1
        ease = max(1.3, ease_factor - 0.2)
    elif rating == "hard":
        interval = max(1, round(previous_interval_days * 1.2))
        ease = max(1.3, ease_factor - 0.1)
    elif rating == "good":
        interval = max(2, round(previous_interval_days * ease_factor))
        ease = ease_factor
    else:
        interval = max(4, round(previous_interval_days * (ease_factor + 0.3)))
        ease = ease_factor + 0.15

    return interval, ease, now + timedelta(days=interval)
