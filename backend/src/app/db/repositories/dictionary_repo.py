from typing import Any

from backend.src.app.db.supabase_client import first_or_none, response_data


class DictionaryRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def get_cache(self, provider: str, query: str) -> dict[str, Any] | None:
        response = (
            self.client.table("dictionary_cache")
            .select("*")
            .eq("provider", provider)
            .eq("query", query.lower())
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def save_cache(self, provider: str, query: str, response_json: Any) -> None:
        self.client.table("dictionary_cache").upsert(
            {
                "provider": provider,
                "query": query.lower(),
                "response_json": response_json,
            },
            on_conflict="provider,query",
        ).execute()

    def upsert_entry(self, entry: dict[str, Any], senses: list[dict[str, Any]]) -> dict[str, Any]:
        response = self.client.table("dictionary_entries").upsert(
            entry,
            on_conflict="lemma,part_of_speech",
        ).execute()
        saved = first_or_none(response)
        if not saved:
            raise RuntimeError("Could not save dictionary entry.")

        existing = (
            self.client.table("dictionary_senses")
            .select("id")
            .eq("entry_id", saved["id"])
            .limit(1)
            .execute()
        )
        if not response_data(existing) and senses:
            rows = [{**sense, "entry_id": saved["id"]} for sense in senses]
            self.client.table("dictionary_senses").insert(rows).execute()
        return saved
