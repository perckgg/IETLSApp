from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import response_data


class ReviewsRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def list_reviews_for_vocab_ids(self, vocab_ids: list[str]) -> list[dict[str, Any]]:
        if not vocab_ids:
            return []
        response = (
            self.client.table("vocabulary_reviews")
            .select("*")
            .in_("user_vocabulary_id", vocab_ids)
            .order("reviewed_at", desc=True)
            .execute()
        )
        return response_data(response) or []

    def create_review(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.client.table("vocabulary_reviews").insert(payload).execute()
        data = response_data(response) or []
        if not data:
            raise RuntimeError("Could not save review.")
        return data[0]

    def latest_for_vocab(self, vocab_id: UUID | str) -> dict[str, Any] | None:
        response = (
            self.client.table("vocabulary_reviews")
            .select("*")
            .eq("user_vocabulary_id", str(vocab_id))
            .order("reviewed_at", desc=True)
            .limit(1)
            .execute()
        )
        data = response_data(response) or []
        return data[0] if data else None

    def list_review_dates_for_user(self, user_id: str) -> list[str]:
        response = (
            self.client.table("vocabulary_reviews")
            .select("reviewed_at, user_vocabulary!inner(user_id)")
            .eq("user_vocabulary.user_id", user_id)
            .order("reviewed_at", desc=True)
            .limit(5000)
            .execute()
        )
        data = response_data(response) or []
        return [row["reviewed_at"] for row in data if "reviewed_at" in row]

