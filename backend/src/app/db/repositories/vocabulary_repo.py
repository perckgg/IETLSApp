from __future__ import annotations

from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class VocabularyRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def save(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.client.table("user_vocabulary").upsert(
            payload,
            on_conflict="user_id,word_or_phrase",
        ).execute()
        saved = first_or_none(response)
        if not saved:
            raise RuntimeError("Could not save vocabulary.")

        # Sync to vocabulary_candidate_notes if source_article_id is present
        article_id = payload.get("source_article_id")
        word_or_phrase = payload.get("word_or_phrase")
        user_id = payload.get("user_id")
        personal_note = payload.get("personal_note")
        if article_id and word_or_phrase and user_id:
            try:
                # Find candidate_id if present
                cand_res = (
                    self.client.table("article_vocabulary_candidates")
                    .select("id")
                    .eq("article_id", str(article_id))
                    .eq("word_or_phrase", word_or_phrase)
                    .limit(1)
                    .execute()
                )
                candidate_id = None
                if cand_res.data:
                    candidate_id = cand_res.data[0]["id"]

                note_payload = {
                    "user_id": str(user_id),
                    "article_id": str(article_id),
                    "word_or_phrase": word_or_phrase,
                    "note": personal_note or "",
                }
                if candidate_id:
                    note_payload["candidate_id"] = str(candidate_id)

                self.client.table("vocabulary_candidate_notes").upsert(
                    note_payload,
                    on_conflict="user_id,article_id,word_or_phrase"
                ).execute()
            except Exception:
                pass

        return saved

    def list(
        self,
        user_id: str,
        search: str | None = None,
        topic: str | None = None,
        status: str | None = None,
        difficulty: int | None = None,
        source_article_id: str | None = None,
        skip: int = 0,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        query = self.client.table("user_vocabulary").select("*").eq("user_id", user_id)
        if search:
            escaped_search = search.replace("%", "\\%").replace("_", "\\_")
            query = query.ilike("word_or_phrase", f"%{escaped_search}%")
        if topic:
            query = query.eq("ielts_topic", topic)
        if status:
            query = query.eq("status", status)
        if difficulty:
            query = query.eq("difficulty", difficulty)
        if source_article_id:
            query = query.eq("source_article_id", source_article_id)
        response = query.order("created_at", desc=True).range(skip, skip + limit - 1).execute()
        return response_data(response) or []

    def get(self, vocab_id: UUID | str) -> dict[str, Any] | None:
        response = self.client.table("user_vocabulary").select("*").eq("id", str(vocab_id)).limit(1).execute()
        return first_or_none(response)

    def update(self, vocab_id: UUID | str, payload: dict[str, Any]) -> dict[str, Any] | None:
        response = self.client.table("user_vocabulary").update(payload).eq("id", str(vocab_id)).execute()
        updated = first_or_none(response)
        if updated and "personal_note" in payload:
            user_id = updated.get("user_id")
            article_id = updated.get("source_article_id")
            word_or_phrase = updated.get("word_or_phrase")
            personal_note = payload["personal_note"]
            if user_id and article_id and word_or_phrase:
                try:
                    cand_res = (
                        self.client.table("article_vocabulary_candidates")
                        .select("id")
                        .eq("article_id", str(article_id))
                        .eq("word_or_phrase", word_or_phrase)
                        .limit(1)
                        .execute()
                    )
                    candidate_id = None
                    if cand_res.data:
                        candidate_id = cand_res.data[0]["id"]

                    note_payload = {
                        "user_id": str(user_id),
                        "article_id": str(article_id),
                        "word_or_phrase": word_or_phrase,
                        "note": personal_note or "",
                    }
                    if candidate_id:
                        note_payload["candidate_id"] = str(candidate_id)

                    self.client.table("vocabulary_candidate_notes").upsert(
                        note_payload,
                        on_conflict="user_id,article_id,word_or_phrase"
                    ).execute()
                except Exception:
                    pass
        return updated

    def delete(self, vocab_id: UUID | str) -> None:
        # Get before deleting to know which note to delete
        vocab = self.get(vocab_id)
        self.client.table("user_vocabulary").delete().eq("id", str(vocab_id)).execute()
        if vocab:
            user_id = vocab.get("user_id")
            article_id = vocab.get("source_article_id")
            word_or_phrase = vocab.get("word_or_phrase")
            if user_id and article_id and word_or_phrase:
                try:
                    self.client.table("vocabulary_candidate_notes").delete().eq("user_id", str(user_id)).eq("article_id", str(article_id)).eq("word_or_phrase", word_or_phrase).execute()
                except Exception:
                    pass

    def count_by_status(self, user_id: str, status: str | None = None) -> int:
        query = self.client.table("user_vocabulary").select("id", count="exact").eq("user_id", user_id)
        if status:
            query = query.eq("status", status)
        response = query.limit(0).execute()
        return getattr(response, "count", 0) or 0

    def status_breakdown(self, user_id: str) -> dict[str, int]:
        return {
            "new": self.count_by_status(user_id, status="new"),
            "learning": self.count_by_status(user_id, status="learning"),
            "mastered": self.count_by_status(user_id, status="mastered"),
        }

    def list_topics(self, user_id: str) -> list[str | None]:
        response = (
            self.client.table("user_vocabulary")
            .select("ielts_topic")
            .eq("user_id", user_id)
            .limit(5000)
            .execute()
        )
        data = response_data(response) or []
        return [row.get("ielts_topic") for row in data]

