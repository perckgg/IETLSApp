from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class AIJobsRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def latest_completed(
        self,
        article_id: UUID | str,
        job_type: str,
        provider: str,
        model: str,
        prompt_version: str,
    ) -> dict[str, Any] | None:
        response = (
            self.client.table("ai_analysis_jobs")
            .select("*")
            .eq("article_id", str(article_id))
            .eq("job_type", job_type)
            .eq("provider", provider)
            .eq("model", model)
            .eq("prompt_version", prompt_version)
            .eq("status", "completed")
            .order("completed_at", desc=True)
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def get_latest_summarization_job(self, article_id: UUID | str) -> dict[str, Any] | None:
        response = (
            self.client.table("ai_analysis_jobs")
            .select("*")
            .eq("article_id", str(article_id))
            .eq("job_type", "summarization")
            .eq("status", "completed")
            .order("completed_at", desc=True)
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def get_latest_questions_job(self, article_id: UUID | str) -> dict[str, Any] | None:
        response = (
            self.client.table("ai_analysis_jobs")
            .select("*")
            .eq("article_id", str(article_id))
            .eq("job_type", "question_generation")
            .eq("status", "completed")
            .order("completed_at", desc=True)
            .limit(1)
            .execute()
        )
        return first_or_none(response)

    def create(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self.client.table("ai_analysis_jobs").insert(payload).execute()
        job = first_or_none(response)
        if not job:
            raise RuntimeError("Could not create AI job.")
        return job

    def get(self, job_id: UUID | str) -> dict[str, Any] | None:
        response = self.client.table("ai_analysis_jobs").select("*").eq("id", str(job_id)).limit(1).execute()
        return first_or_none(response)

    def update(self, job_id: UUID | str, payload: dict[str, Any]) -> dict[str, Any] | None:
        response = self.client.table("ai_analysis_jobs").update(payload).eq("id", str(job_id)).execute()
        return first_or_none(response)

    def replace_candidates(self, article_id: UUID | str, candidates: list[dict[str, Any]]) -> int:
        self.client.table("article_vocabulary_candidates").delete().eq("article_id", str(article_id)).execute()
        if not candidates:
            return 0
        rows = [{**candidate, "article_id": str(article_id)} for candidate in candidates]
        response = self.client.table("article_vocabulary_candidates").insert(rows).execute()
        return len(response_data(response) or [])

    def list_candidates(self, article_id: UUID | str) -> list[dict[str, Any]]:
        response = (
            self.client.table("article_vocabulary_candidates")
            .select("*")
            .eq("article_id", str(article_id))
            .order("priority_score", desc=True)
            .execute()
        )
        return response_data(response) or []

    def delete_for_article(self, article_id: UUID | str) -> None:
        self.client.table("article_vocabulary_candidates").delete().eq("article_id", str(article_id)).execute()
        self.client.table("ai_analysis_jobs").delete().eq("article_id", str(article_id)).execute()
