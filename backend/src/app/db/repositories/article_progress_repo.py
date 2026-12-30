from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class ArticleProgressRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def get(self, user_id: str, article_id: UUID | str) -> dict[str, Any] | None:
        response = (
            self.client.table("user_article_progress")
            .select("*")
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def upsert(
        self,
        user_id: str,
        article_id: UUID | str,
        progress_percent: int,
        additional_seconds: int = 0,
        completed: bool | None = None,
    ) -> dict[str, Any]:
        existing = self.get(user_id, article_id)
        prev_progress = int(existing.get("progress_percent") or 0) if existing else 0
        prev_seconds = int(existing.get("time_spent_seconds") or 0) if existing else 0
        prev_completed = bool(existing.get("completed")) if existing else False

        next_progress = max(prev_progress, max(0, min(100, progress_percent)))
        if completed is False:
            # Explicit unmark: cap below auto-complete threshold so scrolling doesn't immediately re-complete
            next_progress = min(next_progress, 89)
            next_completed = False
        elif completed is True:
            next_progress = 100
            next_completed = True
        else:
            next_completed = prev_completed or next_progress >= 90

        payload = {
            "user_id": user_id,
            "article_id": str(article_id),
            "progress_percent": next_progress,
            "time_spent_seconds": prev_seconds + max(0, additional_seconds),
            "completed": next_completed,
            "last_read_at": datetime.now(UTC).isoformat(),
        }
        response = (
            self.client.table("user_article_progress")
            .upsert(payload, on_conflict="user_id,article_id")
            .execute()
        )
        saved = first_or_none(response)
        if not saved:
            raise RuntimeError("Could not save article reading progress.")
        return saved

    def count_completed(self, user_id: str) -> int:
        response = (
            self.client.table("user_article_progress")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .eq("completed", True)
            .limit(0)
            .execute()
        )
        return getattr(response, "count", 0) or 0

    def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        response = (
            self.client.table("user_article_progress")
            .select("*")
            .eq("user_id", user_id)
            .order("last_read_at", desc=True)
            .limit(500)
            .execute()
        )
        return response_data(response) or []
