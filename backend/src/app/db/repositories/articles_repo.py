from __future__ import annotations

from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class ArticlesRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def ensure_profile(self, user_id: str) -> None:
        self.client.table("app_profiles").upsert(
            {"id": user_id, "display_name": "Personal learner"},
            on_conflict="id",
        ).execute()

    def create(self, payload: dict[str, Any], paragraphs: list[str]) -> dict[str, Any]:
        article = first_or_none(self.client.table("articles").insert(payload).execute())
        if not article:
            raise RuntimeError("Could not create article.")
        paragraph_rows = [
            {
                "article_id": article["id"],
                "paragraph_index": index,
                "content": paragraph,
            }
            for index, paragraph in enumerate(paragraphs, start=1)
        ]
        if paragraph_rows:
            self.client.table("article_paragraphs").insert(paragraph_rows).execute()
        return article

    def list(self, user_id: str, skip: int = 0, limit: int = 50) -> list[dict[str, Any]]:
        response = (
            self.client.table("articles")
            .select("*, article_vocabulary_candidates(count)")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .range(skip, skip + limit - 1)
            .execute()
        )
        data = response_data(response) or []
        for row in data:
            candidates = row.pop("article_vocabulary_candidates", None)
            row["candidate_count"] = candidates[0]["count"] if candidates else 0
        return data

    def list_by_ids(self, article_ids: list[str]) -> list[dict[str, Any]]:
        unique_ids = list(dict.fromkeys(str(aid) for aid in article_ids if aid))
        if not unique_ids:
            return []
        response = (
            self.client.table("articles")
            .select("*, article_vocabulary_candidates(count)")
            .in_("id", unique_ids)
            .order("created_at", desc=True)
            .execute()
        )
        data = response_data(response) or []
        for row in data:
            candidates = row.pop("article_vocabulary_candidates", None)
            row["candidate_count"] = candidates[0]["count"] if candidates else 0
        return data

    def count(self, user_id: str) -> int:
        response = (
            self.client.table("articles")
            .select("id", count="exact")
            .eq("user_id", user_id)
            .limit(0)
            .execute()
        )
        return getattr(response, "count", 0) or 0

    def get(self, article_id: UUID | str) -> dict[str, Any] | None:
        response = self.client.table("articles").select("*").eq("id", str(article_id)).limit(1).execute()
        return first_or_none(response)

    def delete(self, article_id: UUID | str) -> None:
        self.client.table("articles").delete().eq("id", str(article_id)).execute()

    def update(self, article_id: UUID | str, payload: dict[str, Any]) -> dict[str, Any] | None:
        response = self.client.table("articles").update(payload).eq("id", str(article_id)).execute()
        return first_or_none(response)
