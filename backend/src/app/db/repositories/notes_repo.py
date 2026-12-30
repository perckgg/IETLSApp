from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class NotesRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def get_article_note(self, user_id: str, article_id: UUID | str) -> dict[str, Any] | None:
        response = (
            self.client.table("article_notes")
            .select("*")
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def upsert_article_note(self, user_id: str, article_id: UUID | str, content: str) -> dict[str, Any]:
        response = (
            self.client.table("article_notes")
            .upsert(
                {
                    "user_id": user_id,
                    "article_id": str(article_id),
                    "content": content,
                },
                on_conflict="user_id,article_id",
            )
            .execute()
        )
        note = first_or_none(response)
        if not note:
            raise RuntimeError("Could not save article note.")
        return note

    def list_candidate_notes(self, user_id: str, article_id: UUID | str) -> list[dict[str, Any]]:
        response = (
            self.client.table("vocabulary_candidate_notes")
            .select("*")
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .order("updated_at", desc=True)
            .execute()
        )
        return response_data(response) or []

    def upsert_candidate_note(
        self,
        user_id: str,
        article_id: UUID | str,
        word_or_phrase: str,
        note: str,
        candidate_id: UUID | str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "user_id": user_id,
            "article_id": str(article_id),
            "word_or_phrase": word_or_phrase,
            "note": note,
        }
        if candidate_id:
            payload["candidate_id"] = str(candidate_id)
        response = (
            self.client.table("vocabulary_candidate_notes")
            .upsert(payload, on_conflict="user_id,article_id,word_or_phrase")
            .execute()
        )
        saved = first_or_none(response)
        if not saved:
            raise RuntimeError("Could not save vocabulary note.")

        # Sync to user_vocabulary if it exists
        try:
            self.client.table("user_vocabulary").update(
                {"personal_note": note}
            ).eq("user_id", user_id).eq("word_or_phrase", word_or_phrase).execute()
        except Exception:
            pass

        return saved

    def delete_candidate_note(self, user_id: str, article_id: UUID | str, word_or_phrase: str) -> None:
        (
            self.client.table("vocabulary_candidate_notes")
            .delete()
            .eq("user_id", user_id)
            .eq("article_id", str(article_id))
            .eq("word_or_phrase", word_or_phrase)
            .execute()
        )
        # Sync to user_vocabulary if it exists (set personal_note to None/null)
        try:
            self.client.table("user_vocabulary").update(
                {"personal_note": None}
            ).eq("user_id", user_id).eq("word_or_phrase", word_or_phrase).execute()
        except Exception:
            pass
