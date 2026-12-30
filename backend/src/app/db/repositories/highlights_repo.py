from __future__ import annotations

from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class HighlightsRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def list(self, user_id: str, article_id: UUID | str) -> list[dict[str, Any]]:
        response = (
            self.client.table("article_highlights")
            .select("*")
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .order("start_offset")
            .execute()
        )
        return response_data(response) or []

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.client.table("article_highlights").insert(payload).execute()
        highlight = first_or_none(response)
        if not highlight:
            raise RuntimeError("Could not create highlight.")
        return highlight

    def update(
        self,
        user_id: str,
        article_id: UUID | str,
        highlight_id: UUID | str,
        payload: dict[str, Any],
    ) -> dict[str, Any] | None:
        response = (
            self.client.table("article_highlights")
            .update(payload)
            .eq("id", str(highlight_id))
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .execute()
        )
        return first_or_none(response)

    def delete(self, user_id: str, article_id: UUID | str, highlight_id: UUID | str) -> None:
        (
            self.client.table("article_highlights")
            .delete()
            .eq("id", str(highlight_id))
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .execute()
        )
