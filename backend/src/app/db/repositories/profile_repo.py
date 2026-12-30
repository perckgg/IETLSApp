from __future__ import annotations

from typing import Any
from uuid import UUID

from backend.src.app.db.supabase_client import first_or_none, response_data


class ProfileRepository:
    def __init__(self, client: Any) -> None:
        self.client = client

    def get(self, user_id: str) -> dict[str, Any] | None:
        response = (
            self.client.table("app_profiles")
            .select("*")
            .eq("id", str(user_id))
            .limit(1)
            .execute()
        )
        row = first_or_none(response)
        if row and "role" not in row:
            row["role"] = "student"
        return row

    def get_or_create(self, user_id: str) -> dict[str, Any]:
        existing = self.get(user_id)
        if existing:
            return existing
        payload = {"id": str(user_id), "display_name": "Personal learner"}
        response = (
            self.client.table("app_profiles")
            .upsert(payload, on_conflict="id")
            .execute()
        )
        created = first_or_none(response) or payload
        created.setdefault("role", "student")
        created.setdefault("target_band", 8.5)
        created.setdefault("daily_word_goal", 10)
        created.setdefault("daily_article_goal", 1)
        return created

    def update(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.get_or_create(user_id)
        if not payload:
            return self.get_or_create(user_id)
        response = (
            self.client.table("app_profiles")
            .update(payload)
            .eq("id", str(user_id))
            .execute()
        )
        updated = first_or_none(response) or self.get_or_create(user_id)
        updated.setdefault("role", "student")
        return updated

    def list_students(self) -> list[dict[str, Any]]:
        response = (
            self.client.table("app_profiles")
            .select("*")
            .order("created_at", desc=False)
            .limit(200)
            .execute()
        )
        rows = response_data(response) or []
        return [row for row in rows if (row.get("role") or "student") != "teacher"]

    def assign_article(
        self,
        article_id: UUID | str,
        teacher_id: str,
        student_id: UUID | str | None = None,
        note: str | None = None,
    ) -> dict[str, Any]:
        query = (
            self.client.table("article_assignments")
            .select("*")
            .eq("article_id", str(article_id))
        )
        if student_id:
            query = query.eq("student_id", str(student_id))
        else:
            query = query.is_("student_id", "null")
        existing = first_or_none(query.limit(1).execute())
        if existing:
            return existing

        payload = {
            "article_id": str(article_id),
            "teacher_id": str(teacher_id),
            "student_id": str(student_id) if student_id else None,
            "note": note,
        }
        response = self.client.table("article_assignments").insert(payload).execute()
        return first_or_none(response) or payload

    def list_assignments_by_teacher(self, teacher_id: str) -> list[dict[str, Any]]:
        response = (
            self.client.table("article_assignments")
            .select("id, article_id, teacher_id, student_id, note, created_at, articles(title, topic)")
            .eq("teacher_id", str(teacher_id))
            .order("created_at", desc=True)
            .limit(200)
            .execute()
        )
        return response_data(response) or []

    def delete_assignment(self, assignment_id: UUID | str, teacher_id: str) -> None:
        (
            self.client.table("article_assignments")
            .delete()
            .eq("id", str(assignment_id))
            .eq("teacher_id", str(teacher_id))
            .execute()
        )

    def count_assignments_by_teacher(self, teacher_id: str) -> int:
        try:
            response = (
                self.client.table("article_assignments")
                .select("id", count="exact")
                .eq("teacher_id", str(teacher_id))
                .limit(0)
                .execute()
            )
            return getattr(response, "count", 0) or 0
        except Exception:
            return 0

    def list_assigned_article_ids(self, student_id: str) -> list[str]:
        try:
            response = (
                self.client.table("article_assignments")
                .select("article_id")
                .or_(f"student_id.is.null,student_id.eq.{student_id}")
                .limit(500)
                .execute()
            )
            rows = response_data(response) or []
            return [str(r["article_id"]) for r in rows if r.get("article_id")]
        except Exception:
            return []

    def is_article_assigned_to_user(self, article_id: UUID | str, user_id: str) -> bool:
        try:
            response = (
                self.client.table("article_assignments")
                .select("id")
                .eq("article_id", str(article_id))
                .or_(f"student_id.is.null,student_id.eq.{user_id}")
                .limit(1)
                .execute()
            )
            data = response_data(response)
            return isinstance(data, list) and len(data) > 0
        except Exception:
            return False
