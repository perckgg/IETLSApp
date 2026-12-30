from datetime import UTC, datetime, timedelta
from uuid import UUID

from backend.src.app.core.config import get_settings
from backend.src.app.db.repositories.reviews_repo import ReviewsRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.db.supabase_client import response_data
from backend.src.app.services.srs_service import calculate_next_review


def _calculate_streak_from_dates(reviewed_ats: list[str | None]) -> int:
    """Calculate consecutive UTC review days ending today or yesterday."""
    dates = set()
    for reviewed_at in reviewed_ats:
        if not reviewed_at:
            continue
        try:
            dt = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
            dates.add(dt.date())
        except ValueError:
            continue

    if not dates:
        return 0

    today = datetime.now(UTC).date()
    yesterday = today - timedelta(days=1)
    if today not in dates and yesterday not in dates:
        return 0

    streak = 0
    current_date = today if today in dates else yesterday
    while current_date in dates:
        streak += 1
        current_date -= timedelta(days=1)
    return streak


def _is_review_due(reviews: list[dict], now: datetime) -> bool:
    if not reviews:
        return True
    latest = max(reviews, key=lambda r: r.get("reviewed_at") or "")
    next_review_at = latest.get("next_review_at")
    if not next_review_at:
        return True
    due_at = datetime.fromisoformat(next_review_at.replace("Z", "+00:00"))
    return due_at <= now


class ReviewService:
    def __init__(
        self,
        vocabulary_repo: VocabularyRepository,
        reviews_repo: ReviewsRepository,
        user_id: str | None = None,
    ) -> None:
        self.vocabulary_repo = vocabulary_repo
        self.reviews_repo = reviews_repo
        self.settings = get_settings()
        self.user_id = user_id or self.settings.supabase_default_user_id

    def due_today(self, vocab_rows: list[dict] | None = None) -> list[dict]:
        now = datetime.now(UTC)
        due: list[dict] = []

        if vocab_rows is not None:
            vocab_ids = [row["id"] for row in vocab_rows if row.get("status") != "mastered"]
            if not vocab_ids:
                return []
            reviews = self.reviews_repo.list_reviews_for_vocab_ids(vocab_ids)
            latest_by_vocab: dict[str, dict] = {}
            for review in reviews:
                latest_by_vocab.setdefault(review["user_vocabulary_id"], review)

            for vocab in vocab_rows:
                if vocab.get("status") == "mastered":
                    continue
                latest = latest_by_vocab.get(vocab["id"])
                if not latest:
                    due.append(
                        {
                            "vocabulary": vocab,
                            "latest_interval_days": 1,
                            "latest_ease_factor": 2.5,
                            "next_review_at": None,
                        }
                    )
                    continue
                next_review_at = latest.get("next_review_at")
                if not next_review_at:
                    due.append(
                        {
                            "vocabulary": vocab,
                            "latest_interval_days": latest.get("interval_days") or 1,
                            "latest_ease_factor": float(latest.get("ease_factor") or 2.5),
                            "next_review_at": None,
                        }
                    )
                    continue
                due_at = datetime.fromisoformat(next_review_at.replace("Z", "+00:00"))
                if due_at <= now:
                    due.append(
                        {
                            "vocabulary": vocab,
                            "latest_interval_days": latest.get("interval_days") or 1,
                            "latest_ease_factor": float(latest.get("ease_factor") or 2.5),
                            "next_review_at": next_review_at,
                        }
                    )
            return due

        response = (
            self.vocabulary_repo.client.table("user_vocabulary")
            .select("*, vocabulary_reviews(next_review_at, interval_days, ease_factor, reviewed_at)")
            .eq("user_id", self.user_id)
            .neq("status", "mastered")
            .execute()
        )
        vocab_rows = response_data(response) or []

        for vocab in vocab_rows:
            reviews = vocab.get("vocabulary_reviews") or []
            vocab_copy = {k: v for k, v in vocab.items() if k != "vocabulary_reviews"}
            if not reviews:
                due.append(
                    {
                        "vocabulary": vocab_copy,
                        "latest_interval_days": 1,
                        "latest_ease_factor": 2.5,
                        "next_review_at": None,
                    }
                )
                continue

            latest = max(reviews, key=lambda r: r.get("reviewed_at") or "")
            next_review_at = latest.get("next_review_at")
            if not next_review_at:
                due.append(
                    {
                        "vocabulary": vocab_copy,
                        "latest_interval_days": latest.get("interval_days") or 1,
                        "latest_ease_factor": float(latest.get("ease_factor") or 2.5),
                        "next_review_at": None,
                    }
                )
                continue
            due_at = datetime.fromisoformat(next_review_at.replace("Z", "+00:00"))
            if due_at <= now:
                due.append(
                    {
                        "vocabulary": vocab_copy,
                        "latest_interval_days": latest.get("interval_days") or 1,
                        "latest_ease_factor": float(latest.get("ease_factor") or 2.5),
                        "next_review_at": next_review_at,
                    }
                )
        return due

    def answer(self, vocab_id: UUID, rating: str) -> dict:
        vocab = self.vocabulary_repo.get(vocab_id)
        if not vocab or str(vocab.get("user_id")) != str(self.user_id):
            from backend.src.app.core.errors import AppError
            raise AppError("Vocabulary not found or access denied.")

        latest = self.reviews_repo.latest_for_vocab(vocab_id)
        previous_interval = int(latest.get("interval_days") or 1) if latest else 1
        ease_factor = float(latest.get("ease_factor") or 2.5) if latest else 2.5
        interval, ease, next_review_at = calculate_next_review(rating, previous_interval, ease_factor)
        review = self.reviews_repo.create_review(
            {
                "user_vocabulary_id": str(vocab_id),
                "rating": rating,
                "next_review_at": next_review_at.isoformat(),
                "interval_days": interval,
                "ease_factor": ease,
            }
        )
        self.vocabulary_repo.update(vocab_id, {"status": "learning"})
        return review

    def get_streak(self, vocab_ids: list[str]) -> int:
        reviews = self.reviews_repo.list_reviews_for_vocab_ids(vocab_ids)
        if not reviews:
            return 0
        return _calculate_streak_from_dates([r.get("reviewed_at") for r in reviews])

    def count_due_today(self) -> int:
        now = datetime.now(UTC)
        response = (
            self.vocabulary_repo.client.table("user_vocabulary")
            .select("id, status, vocabulary_reviews(next_review_at, reviewed_at)")
            .eq("user_id", self.user_id)
            .neq("status", "mastered")
            .execute()
        )
        vocab_rows = response_data(response) or []
        return sum(1 for vocab in vocab_rows if _is_review_due(vocab.get("vocabulary_reviews") or [], now))

    def get_streak_for_user(self, user_id: str) -> int:
        reviewed_ats = self.reviews_repo.list_review_dates_for_user(user_id)
        if not reviewed_ats:
            return 0
        return _calculate_streak_from_dates(reviewed_ats)

    def get_streak_and_recent_activity(self, user_id: str, days: int = 7) -> tuple[int, list[dict]]:
        reviewed_ats = self.reviews_repo.list_review_dates_for_user(user_id) or []
        streak = _calculate_streak_from_dates(reviewed_ats) if reviewed_ats else 0

        today = datetime.now(UTC).date()
        counts_by_day: dict[str, int] = {}
        for offset in range(days - 1, -1, -1):
            day_str = (today - timedelta(days=offset)).isoformat()
            counts_by_day[day_str] = 0

        for reviewed_at in reviewed_ats:
            if not reviewed_at:
                continue
            try:
                dt = datetime.fromisoformat(str(reviewed_at).replace("Z", "+00:00"))
                day_str = dt.date().isoformat()
                if day_str in counts_by_day:
                    counts_by_day[day_str] += 1
            except ValueError:
                continue

        activity = [{"date": day, "reviews_count": count} for day, count in counts_by_day.items()]
        return streak, activity
