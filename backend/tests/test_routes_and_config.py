from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from backend.src.app.api.deps import (
    ai_jobs_repo,
    article_progress_repo,
    articles_repo,
    get_current_user_id,
    profile_repo,
    reviews_repo,
    vocabulary_repo,
)
from backend.src.app.db.repositories.article_progress_repo import ArticleProgressRepository
from backend.src.app.db.repositories.profile_repo import ProfileRepository
from backend.src.app.core.config import Settings
from backend.src.app.main import app

USER_ID = "00000000-0000-0000-0000-000000000000"
ARTICLE_ID = UUID("00000000-0000-0000-0000-000000000010")
VOCAB_ID = UUID("00000000-0000-0000-0000-000000000020")


def test_settings_accepts_new_and_legacy_ai_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_TEMPERATURE", "0.45")
    monkeypatch.setenv("GROQ_MAX_TOKENS", "2048")
    legacy = Settings(_env_file=None)
    assert legacy.ai_temperature == 0.45
    assert legacy.groq_temperature == 0.45
    assert legacy.ai_max_tokens == 2048
    assert legacy.groq_max_tokens == 2048

    monkeypatch.setenv("AI_TEMPERATURE", "0.15")
    monkeypatch.setenv("AI_MAX_TOKENS", "3072")
    modern = Settings(_env_file=None)
    assert modern.ai_temperature == 0.15
    assert modern.groq_temperature == 0.15
    assert modern.ai_max_tokens == 3072
    assert modern.groq_max_tokens == 3072


def test_get_current_user_id_validates_jwt_and_missing_token(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "unit-test-jwt-secret-key-32-bytes!"
    fake_settings = Settings(_env_file=None, SUPABASE_JWT_SECRET=secret)
    monkeypatch.setattr("backend.src.app.api.deps.get_settings", lambda: fake_settings)

    with pytest.raises(HTTPException) as missing_exc:
        get_current_user_id(credentials=None, token=None)
    assert missing_exc.value.status_code == 401

    valid_token = jwt.encode(
        {"sub": USER_ID, "exp": datetime.now(UTC) + timedelta(minutes=10)},
        secret,
        algorithm="HS256",
    )
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=valid_token)
    assert get_current_user_id(credentials=creds) == USER_ID

    expired_token = jwt.encode(
        {"sub": USER_ID, "exp": datetime.now(UTC) - timedelta(minutes=5)},
        secret,
        algorithm="HS256",
    )
    with pytest.raises(HTTPException) as expired_exc:
        get_current_user_id(credentials=None, token=expired_token)
    assert expired_exc.value.status_code == 401


def test_vocabulary_save_and_list_routes() -> None:
    mock_vocab = MagicMock()
    saved_row = {
        "id": str(VOCAB_ID),
        "user_id": USER_ID,
        "word_or_phrase": "mitigate",
        "lemma": "mitigate",
        "part_of_speech": "verb",
        "definition_en": "make less severe",
        "difficulty": 4,
        "status": "new",
    }
    mock_vocab.save.return_value = saved_row
    mock_vocab.list.return_value = [saved_row]

    app.dependency_overrides[vocabulary_repo] = lambda: mock_vocab
    try:
        client = TestClient(app)
        save_resp = client.post(
            "/api/vocabulary/save",
            json={"word_or_phrase": "mitigate", "part_of_speech": "verb", "difficulty": 4},
        )
        list_resp = client.get("/api/vocabulary?search=mit&status_filter=new&difficulty=4")
    finally:
        app.dependency_overrides.pop(vocabulary_repo, None)

    assert save_resp.status_code == 201
    assert save_resp.json()["word_or_phrase"] == "mitigate"
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1
    mock_vocab.list.assert_called_once_with(
        user_id=USER_ID,
        search="mit",
        topic=None,
        status="new",
        difficulty=4,
        source_article_id=None,
        skip=0,
        limit=500,
    )


def test_review_routes_today_and_answer() -> None:
    mock_vocab = MagicMock()
    vocab_row = {
        "id": str(VOCAB_ID),
        "user_id": USER_ID,
        "word_or_phrase": "ubiquitous",
        "difficulty": 3,
        "status": "learning",
    }
    mock_vocab.get.return_value = vocab_row
    execute_res = MagicMock()
    execute_res.data = [{**vocab_row, "vocabulary_reviews": []}]
    mock_vocab.client.table.return_value.select.return_value.eq.return_value.neq.return_value.execute.return_value = execute_res

    mock_reviews = MagicMock()
    mock_reviews.latest_for_vocab.return_value = None
    next_due = (datetime.now(UTC) + timedelta(days=3)).isoformat()
    mock_reviews.create_review.return_value = {
        "interval_days": 3,
        "ease_factor": 2.5,
        "next_review_at": next_due,
    }

    app.dependency_overrides[vocabulary_repo] = lambda: mock_vocab
    app.dependency_overrides[reviews_repo] = lambda: mock_reviews
    try:
        client = TestClient(app)
        today_resp = client.get("/api/reviews/today")
        answer_resp = client.post(f"/api/reviews/{VOCAB_ID}/answer", json={"rating": "good"})
        bad_resp = client.post(f"/api/reviews/{VOCAB_ID}/answer", json={"rating": "invalid"})
    finally:
        app.dependency_overrides.pop(vocabulary_repo, None)
        app.dependency_overrides.pop(reviews_repo, None)

    assert today_resp.status_code == 200
    assert today_resp.json()[0]["vocabulary"]["word_or_phrase"] == "ubiquitous"
    assert answer_resp.status_code == 200
    assert answer_resp.json()["rating"] == "good"
    assert bad_resp.status_code == 422


def test_ai_tools_and_summary_routes() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {
        "id": str(ARTICLE_ID),
        "user_id": USER_ID,
        "title": "Urban Heat Islands",
        "content": "Cities trap heat because concrete absorbs solar radiation.",
    }
    mock_jobs = MagicMock()
    mock_jobs.get_latest_summarization_job.return_value = None
    mock_jobs.get_latest_questions_job.return_value = {"result_json": {"questions": []}}

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[ai_jobs_repo] = lambda: mock_jobs
    try:
        with patch("backend.src.app.services.ai_provider_service.AIProviderService.complete_json", new_callable=AsyncMock) as mock_ai:
            mock_ai.side_effect = [
                {"main_idea": "Urban materials retain heat."},
                {
                    "english_summary": ["Cities retain heat."],
                    "vietnamese_summary": ["Thành phố giữ nhiệt."],
                },
            ]
            client = TestClient(app)
            explain_resp = client.post(
                "/api/ai/explain-sentence",
                json={"sentence": "Cities trap heat because concrete absorbs radiation."},
            )
            summary_resp = client.post(f"/api/articles/{ARTICLE_ID}/summary")
            questions_resp = client.get(f"/api/articles/{ARTICLE_ID}/questions")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(ai_jobs_repo, None)

    assert explain_resp.status_code == 200
    assert explain_resp.json()["main_idea"] == "Urban materials retain heat."
    assert summary_resp.status_code == 200
    assert summary_resp.json()["english_summary"] == "Cities retain heat."
    assert summary_resp.json()["vietnamese_summary"] == "Thành phố giữ nhiệt."
    assert questions_resp.status_code == 200
    assert questions_resp.json() == {"questions": []}


def test_article_pdf_export_route_returns_pdf_bytes() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {
        "id": str(ARTICLE_ID),
        "user_id": USER_ID,
        "title": "Biodiversity Loss",
        "content": "Habitat fragmentation threatens pollinators across temperate regions.",
        "topic": "Environment",
        "source_name": "Science Daily",
    }
    mock_jobs = MagicMock()
    mock_jobs.list_candidates.return_value = [
        {
            "word_or_phrase": "fragmentation",
            "part_of_speech": "noun",
            "priority_score": 8,
            "simple_explanation": "breaking into smaller parts",
            "original_sentence": "Habitat fragmentation threatens pollinators.",
            "paraphrases": ["division"],
            "collocations": ["habitat fragmentation"],
        }
    ]
    mock_jobs.get_latest_questions_job.return_value = None

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[ai_jobs_repo] = lambda: mock_jobs
    try:
        client = TestClient(app)
        resp = client.get(f"/api/articles/{ARTICLE_ID}/export.pdf")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(ai_jobs_repo, None)

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")


def test_article_progress_routes_and_monotonic_upsert() -> None:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID), "user_id": USER_ID}

    mock_client = MagicMock()
    select_res = MagicMock()
    select_res.data = [
        {
            "id": "00000000-0000-0000-0000-000000000099",
            "user_id": USER_ID,
            "article_id": str(ARTICLE_ID),
            "progress_percent": 60,
            "time_spent_seconds": 45,
            "completed": False,
        }
    ]
    mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value = select_res
    upsert_res = MagicMock()
    upsert_res.data = [
        {
            "id": "00000000-0000-0000-0000-000000000099",
            "user_id": USER_ID,
            "article_id": str(ARTICLE_ID),
            "progress_percent": 60,
            "time_spent_seconds": 65,
            "completed": False,
        }
    ]
    mock_client.table.return_value.upsert.return_value.execute.return_value = upsert_res

    real_repo = ArticleProgressRepository(mock_client)
    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[article_progress_repo] = lambda: real_repo
    try:
        client = TestClient(app)
        get_resp = client.get(f"/api/articles/{ARTICLE_ID}/progress")
        put_resp = client.put(
            f"/api/articles/{ARTICLE_ID}/progress",
            json={"progress_percent": 40, "time_spent_seconds": 20},
        )
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(article_progress_repo, None)

    assert get_resp.status_code == 200
    assert get_resp.json()["progress_percent"] == 60
    assert put_resp.status_code == 200
    upsert_payload = mock_client.table.return_value.upsert.call_args[0][0]
    assert upsert_payload["progress_percent"] == 60
    assert upsert_payload["time_spent_seconds"] == 65
    assert upsert_payload["completed"] is False


def test_profile_and_teacher_routes_enforce_role_and_generate_report() -> None:
    mock_prof = MagicMock()
    mock_prof.get_or_create.return_value = {
        "id": USER_ID,
        "display_name": "Student A",
        "target_band": 8.0,
        "current_band": 6.5,
        "daily_word_goal": 10,
        "daily_article_goal": 1,
        "role": "student",
    }
    mock_prof.update.return_value = {
        "id": USER_ID,
        "display_name": "Student A",
        "target_band": 8.5,
        "current_band": 7.0,
        "daily_word_goal": 15,
        "daily_article_goal": 1,
        "role": "student",
    }

    app.dependency_overrides[profile_repo] = lambda: mock_prof
    try:
        client = TestClient(app)
        get_prof = client.get("/api/profile")
        patch_prof = client.patch("/api/profile", json={"target_band": 8.5, "daily_word_goal": 15})
        forbidden_teacher = client.get("/api/teacher/class-progress")
    finally:
        app.dependency_overrides.pop(profile_repo, None)

    assert get_prof.status_code == 200
    assert get_prof.json()["role"] == "student"
    assert patch_prof.status_code == 200
    assert patch_prof.json()["target_band"] == 8.5
    assert forbidden_teacher.status_code == 403

    mock_prof.get_or_create.return_value = {
        "id": USER_ID,
        "display_name": "Ms. Teacher",
        "target_band": 8.5,
        "role": "teacher",
    }
    mock_prof.list_students.return_value = [
        {"id": "11111111-1111-1111-1111-111111111111", "display_name": "Alex", "target_band": 7.5}
    ]
    mock_prof.count_assignments_by_teacher.return_value = 2

    mock_art = MagicMock()
    mock_art.count.return_value = 3
    mock_vocab = MagicMock()
    mock_vocab.count_by_status.side_effect = [8, 4]
    mock_vocab.list.return_value = [
        {"word_or_phrase": "mitigate", "status": "learning", "difficulty": 4}
    ]
    mock_rev = MagicMock()
    mock_rev.list_review_dates_for_user.return_value = []
    mock_prog = MagicMock()
    mock_prog.count_completed.return_value = 1

    app.dependency_overrides[profile_repo] = lambda: mock_prof
    app.dependency_overrides[articles_repo] = lambda: mock_art
    app.dependency_overrides[vocabulary_repo] = lambda: mock_vocab
    app.dependency_overrides[reviews_repo] = lambda: mock_rev
    app.dependency_overrides[article_progress_repo] = lambda: mock_prog
    try:
        client = TestClient(app)
        class_resp = client.get("/api/teacher/class-progress")
        mock_vocab.count_by_status.side_effect = [8, 4]
        pdf_resp = client.get("/api/teacher/progress-report.pdf")
    finally:
        app.dependency_overrides.pop(profile_repo, None)
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(vocabulary_repo, None)
        app.dependency_overrides.pop(reviews_repo, None)
        app.dependency_overrides.pop(article_progress_repo, None)

    assert class_resp.status_code == 200
    assert class_resp.json()["total_students"] == 1
    assert class_resp.json()["hardest_words"][0]["word_or_phrase"] == "mitigate"
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")


def test_writing_feedback_route_returns_evaluation() -> None:
    with patch(
        "backend.src.app.services.ai_provider_service.AIProviderService.complete_json",
        new_callable=AsyncMock,
    ) as mock_ai:
        mock_ai.return_value = {
            "estimated_band": 7.5,
            "criteria": {"task_response": {"band": 7.5, "comment": "Clear thesis."}},
            "strengths": ["Clear structure"],
            "improvements": ["Use more varied passive structures"],
        }
        client = TestClient(app)
        resp = client.post(
            "/api/ai/writing-feedback",
            json={
                "task_type": "Task 2",
                "prompt_question": "Discuss public transport investment.",
                "essay": "Governments should allocate substantial funding to public transit networks because congestion harms urban productivity.",
            },
        )

    assert resp.status_code == 200
    assert resp.json()["estimated_band"] == 7.5


def test_progress_summary_uses_mock_article_progress_repo() -> None:
    from backend.src.app.api.routes_progress import progress_summary

    mock_articles = MagicMock()
    mock_articles.count.return_value = 2
    mock_vocab = MagicMock()
    mock_vocab.count_by_status.side_effect = [5, 1]
    mock_vocab.status_breakdown.return_value = {"new": 2, "learning": 2, "mastered": 1}
    mock_vocab.list_topics.return_value = ["Education"]
    exec_res = MagicMock()
    exec_res.data = []
    mock_vocab.client.table.return_value.select.return_value.eq.return_value.neq.return_value.execute.return_value = exec_res
    mock_reviews = MagicMock()
    mock_reviews.list_review_dates_for_user.return_value = []
    mock_prog = MagicMock()
    mock_prog.count_completed.return_value = 2

    summary = progress_summary(
        article_repository=mock_articles,
        vocab_repository=mock_vocab,
        review_repository=mock_reviews,
        progress_repository=mock_prog,
        user_id=USER_ID,
    )
    assert summary["completed_articles_count"] == 2
    assert summary["vocab_breakdown"] == {"new": 2, "learning": 2, "mastered": 1}


def test_unmark_completed_progress_caps_below_auto_complete() -> None:
    mock_client = MagicMock()
    select_res = MagicMock()
    select_res.data = [
        {
            "id": "00000000-0000-0000-0000-000000000099",
            "user_id": USER_ID,
            "article_id": str(ARTICLE_ID),
            "progress_percent": 100,
            "time_spent_seconds": 120,
            "completed": True,
        }
    ]
    mock_client.table.return_value.select.return_value.eq.return_value.eq.return_value.limit.return_value.execute.return_value = select_res
    mock_client.table.return_value.upsert.return_value.execute.return_value = MagicMock(
        data=[{"article_id": str(ARTICLE_ID), "user_id": USER_ID, "progress_percent": 89, "time_spent_seconds": 120, "completed": False}]
    )

    repo = ArticleProgressRepository(mock_client)
    repo.upsert(user_id=USER_ID, article_id=ARTICLE_ID, progress_percent=100, additional_seconds=0, completed=False)
    upsert_payload = mock_client.table.return_value.upsert.call_args[0][0]
    assert upsert_payload["progress_percent"] == 89
    assert upsert_payload["completed"] is False


def test_assigned_article_job_access_and_non_owner_force_analyze_guard() -> None:
    other_user = "11111111-1111-1111-1111-111111111111"
    job_id = UUID("00000000-0000-0000-0000-000000000033")

    mock_articles = MagicMock()
    mock_articles.get.return_value = {"id": str(ARTICLE_ID), "user_id": other_user, "content": "Sample text."}
    mock_articles.client.table.return_value.select.return_value.eq.return_value.or_.return_value.limit.return_value.execute.return_value = MagicMock(
        data=[{"id": "assign-1"}]
    )

    mock_jobs = MagicMock()
    mock_jobs.get.return_value = {
        "id": str(job_id),
        "article_id": str(ARTICLE_ID),
        "status": "completed",
        "result_json": {"recommended_words": []},
    }

    app.dependency_overrides[articles_repo] = lambda: mock_articles
    app.dependency_overrides[ai_jobs_repo] = lambda: mock_jobs
    try:
        client = TestClient(app)
        job_resp = client.get(f"/api/articles/jobs/{job_id}")
        force_resp = client.post(f"/api/articles/{ARTICLE_ID}/analyze?force=true")
    finally:
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(ai_jobs_repo, None)

    assert job_resp.status_code == 200
    assert force_resp.status_code == 403


def test_teacher_assign_idempotent_assignments_list_delete_and_escaped_pdf() -> None:
    mock_client = MagicMock()
    existing_row = {"id": "a1", "article_id": str(ARTICLE_ID), "teacher_id": USER_ID, "student_id": None}
    mock_client.table.return_value.select.return_value.eq.return_value.is_.return_value.limit.return_value.execute.return_value = MagicMock(
        data=[existing_row]
    )
    prof_repo = ProfileRepository(mock_client)
    res = prof_repo.assign_article(ARTICLE_ID, USER_ID, student_id=None)
    assert res == existing_row
    mock_client.table.return_value.insert.assert_not_called()

    mock_prof = MagicMock()
    mock_prof.get_or_create.return_value = {"id": USER_ID, "display_name": "Teacher", "role": "teacher"}
    mock_prof.list_assignments_by_teacher.return_value = [
        {
            "id": "00000000-0000-0000-0000-000000000044",
            "article_id": str(ARTICLE_ID),
            "student_id": None,
            "note": None,
            "created_at": None,
            "articles": {"title": "Urban Heat & Cooling", "topic": "Environment"},
        }
    ]
    mock_prof.list_students.return_value = [
        {"id": "11111111-1111-1111-1111-111111111111", "display_name": "Alice & <Bob>", "target_band": 8.0}
    ]
    mock_prof.count_assignments_by_teacher.return_value = 1

    mock_art = MagicMock()
    mock_art.count.return_value = 1
    mock_vocab = MagicMock()
    mock_vocab.count_by_status.side_effect = [2, 1]
    mock_vocab.list.return_value = [{"word_or_phrase": "mitigate & adapt", "status": "learning", "difficulty": 4}]
    mock_rev = MagicMock()
    mock_rev.list_review_dates_for_user.return_value = []
    mock_prog = MagicMock()
    mock_prog.count_completed.return_value = 1

    app.dependency_overrides[profile_repo] = lambda: mock_prof
    app.dependency_overrides[articles_repo] = lambda: mock_art
    app.dependency_overrides[vocabulary_repo] = lambda: mock_vocab
    app.dependency_overrides[reviews_repo] = lambda: mock_rev
    app.dependency_overrides[article_progress_repo] = lambda: mock_prog
    try:
        client = TestClient(app)
        list_resp = client.get("/api/teacher/assignments")
        del_resp = client.delete("/api/teacher/assignments/00000000-0000-0000-0000-000000000044")
        pdf_resp = client.get("/api/teacher/progress-report.pdf")
    finally:
        app.dependency_overrides.pop(profile_repo, None)
        app.dependency_overrides.pop(articles_repo, None)
        app.dependency_overrides.pop(vocabulary_repo, None)
        app.dependency_overrides.pop(reviews_repo, None)
        app.dependency_overrides.pop(article_progress_repo, None)

    assert list_resp.status_code == 200
    assert list_resp.json()[0]["article_title"] == "Urban Heat & Cooling"
    assert del_resp.status_code == 204
    assert pdf_resp.status_code == 200
    assert pdf_resp.content.startswith(b"%PDF-")
