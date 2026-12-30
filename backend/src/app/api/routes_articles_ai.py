from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from backend.src.app.api.deps import (
    ai_jobs_repo,
    articles_repo,
    get_article_with_ownership,
    get_current_user_id,
    to_http_error,
)
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.ai import (
    AnalyzeArticleResponse,
    ComprehensionQuestionsResponse,
    VocabularyCandidate,
)
from backend.src.app.services.ai_provider_service import AIProviderService
from backend.src.app.services.vocabulary_analyzer_service import VocabularyAnalyzerService

router = APIRouter(prefix="/{article_id}", tags=["articles"])


def parse_markdown_summary(summary_text: str) -> tuple[str, str]:
    if not summary_text:
        return "", ""

    english_marker = "# 🇬🇧 English Summary"
    vietnamese_marker = "# 🇻🇳 Tóm tắt Tiếng Việt"

    english_part = ""
    vietnamese_part = ""

    if english_marker in summary_text and vietnamese_marker in summary_text:
        parts = summary_text.split(vietnamese_marker)
        english_part = parts[0].replace(english_marker, "").strip()
        vietnamese_part = parts[1].strip()
    elif english_marker in summary_text:
        english_part = summary_text.replace(english_marker, "").strip()
    elif vietnamese_marker in summary_text:
        vietnamese_part = summary_text.replace(vietnamese_marker, "").strip()
    else:
        english_part = summary_text

    return english_part, vietnamese_part


@router.post("/analyze", response_model=AnalyzeArticleResponse)
def analyze_article(
    background_tasks: BackgroundTasks,
    force: bool = False,
    provider: str = "groq",
    model: str | None = None,
    extraction_mode: str = "ai_only",
    analysis_mode: str = "standard",
    article_repository: ArticlesRepository = Depends(articles_repo),
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    user_id: str = Depends(get_current_user_id),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    """Analyze article vocabulary.

    extraction_mode: "ai_only" (default) or "spacy_hybrid" (spaCy pre-filter + AI refine).
    analysis_mode: "economy", "standard", or "premium".
    """
    if force and article.get("user_id") and str(article.get("user_id")) != str(user_id):
        raise HTTPException(
            status_code=403,
            detail="Only the article owner can force re-analysis of a shared article.",
        )

    article_id = UUID(str(article["id"]))
    service = VocabularyAnalyzerService(
        article_repository,
        jobs_repository,
        vocab_repo=VocabularyRepository(article_repository.client),
        user_id=user_id,
    )
    try:
        scheduled = service.schedule(
            article_id,
            force=force,
            provider=provider,
            model=model,
            extraction_mode=extraction_mode,
            analysis_mode=analysis_mode,
        )
        if scheduled["status"] == "pending":
            background_tasks.add_task(
                service.run_job,
                scheduled["id"],
                article_id,
                provider,
                model,
                extraction_mode,
                analysis_mode,
            )
        return {
            "job_id": scheduled["id"],
            "article_id": article_id,
            "status": scheduled["status"],
            "message": scheduled["message"],
            "candidates_count": scheduled.get("candidates_count"),
        }
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/vocabulary-candidates", response_model=list[VocabularyCandidate])
def list_candidates(
    repo: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> list[dict]:
    try:
        return repo.list_candidates(UUID(str(article["id"])))
    except Exception as exc:
        raise to_http_error(exc) from exc


def _extract_summary_payload(existing_job: dict) -> dict:
    result_json = existing_job.get("result_json", {})
    summary = result_json.get("summary")
    english_summary = result_json.get("english_summary")
    vietnamese_summary = result_json.get("vietnamese_summary")

    if not english_summary or not vietnamese_summary:
        english_summary, vietnamese_summary = parse_markdown_summary(summary or "")

    return {
        "summary": summary,
        "english_summary": english_summary,
        "vietnamese_summary": vietnamese_summary,
    }


@router.get("/summary")
def get_article_summary(
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    """Get the cached summary of an article if it exists."""
    article_id = UUID(str(article["id"]))
    existing_job = jobs_repository.get_latest_summarization_job(article_id)
    if existing_job:
        return _extract_summary_payload(existing_job)

    return {"summary": None, "english_summary": None, "vietnamese_summary": None}


@router.post("/summary")
async def generate_article_summary(
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    article_id = UUID(str(article["id"]))
    existing_job = jobs_repository.get_latest_summarization_job(article_id)
    if existing_job:
        return _extract_summary_payload(existing_job)

    ai_service = AIProviderService()

    system_prompt = (
        "You are an expert AI assistant that summarizes English articles for IELTS learners. "
        "Create a concise, easy-to-understand summary of the provided article in English and Vietnamese. "
        "You MUST respond with a JSON object containing exactly two keys:\n"
        "1. 'english_summary': An array of strings, where each string is a paragraph of the English summary (2-3 paragraphs total, no headers).\n"
        "2. 'vietnamese_summary': An array of strings, where each string is a paragraph of the Vietnamese summary (2-3 paragraphs total, no headers).\n\n"
        "Example JSON format:\n"
        "{\n"
        "  \"english_summary\": [\n"
        "    \"First paragraph of English summary.\",\n"
        "    \"Second paragraph of English summary.\"\n"
        "  ],\n"
        "  \"vietnamese_summary\": [\n"
        "    \"Paragraph đầu tiên của tóm tắt.\",\n"
        "    \"Paragraph thứ hai của tóm tắt.\"\n"
        "  ]\n"
        "}"
    )
    user_prompt = f"Title: {article.get('title')}\n\nContent: {article.get('content')}"

    try:
        result = await ai_service.complete_json(
            system_prompt,
            user_prompt,
            max_tokens=1500,
            pdf_base64=article.get("pdf_base64"),
        )

        english_data = result.get("english_summary") or result.get("english") or []
        vietnamese_data = result.get("vietnamese_summary") or result.get("vietnamese") or []

        # Handle string fallbacks in case the AI outputs a raw string instead of a list
        if isinstance(english_data, str):
            english_paragraphs = [p.strip() for p in english_data.split("\n\n") if p.strip()]
        elif isinstance(english_data, list):
            english_paragraphs = [str(p).strip() for p in english_data if str(p).strip()]
        else:
            english_paragraphs = []

        if isinstance(vietnamese_data, str):
            vietnamese_paragraphs = [p.strip() for p in vietnamese_data.split("\n\n") if p.strip()]
        elif isinstance(vietnamese_data, list):
            vietnamese_paragraphs = [str(p).strip() for p in vietnamese_data if str(p).strip()]
        else:
            vietnamese_paragraphs = []

        english_summary = "\n\n".join(english_paragraphs)
        vietnamese_summary = "\n\n".join(vietnamese_paragraphs)

        if not english_paragraphs and not vietnamese_paragraphs:
            summary_text = result.get("summary") or "Could not generate summary."
            english_summary, vietnamese_summary = parse_markdown_summary(summary_text)
        else:
            summary_parts = []
            if english_paragraphs:
                summary_parts.append(f"# 🇬🇧 English Summary\n\n{english_summary}")
            if vietnamese_paragraphs:
                summary_parts.append(f"# 🇻🇳 Tóm tắt Tiếng Việt\n\n{vietnamese_summary}")
            summary_text = "\n\n".join(summary_parts)

        jobs_repository.create({
            "article_id": str(article_id),
            "job_type": "summarization",
            "provider": ai_service.provider,
            "model": ai_service.model,
            "status": "completed",
            "result_json": {
                "summary": summary_text,
                "english_summary": english_summary,
                "vietnamese_summary": vietnamese_summary,
            },
            "completed_at": datetime.now(UTC).isoformat(),
        })

        return {
            "summary": summary_text,
            "english_summary": english_summary,
            "vietnamese_summary": vietnamese_summary,
        }
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.get("/questions", response_model=ComprehensionQuestionsResponse)
def get_article_questions(
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    """Get the cached comprehension questions of an article if they exist."""
    article_id = UUID(str(article["id"]))
    job = jobs_repository.get_latest_questions_job(article_id)
    if job and job.get("result_json"):
        return job.get("result_json")

    return {"questions": []}


@router.post("/questions", response_model=ComprehensionQuestionsResponse)
async def generate_article_questions(
    provider: str | None = None,
    model: str | None = None,
    jobs_repository: AIJobsRepository = Depends(ai_jobs_repo),
    article: dict = Depends(get_article_with_ownership),
) -> dict:
    """Generate reading comprehension questions for an article using AI."""
    article_id = UUID(str(article["id"]))

    # Check cache first
    job = jobs_repository.get_latest_questions_job(article_id)
    if job and job.get("result_json"):
        return job.get("result_json")

    ai_service = AIProviderService(provider=provider, model=model)
    prompt_path = Path(__file__).resolve().parents[1] / "prompts" / "question_generation_prompt.md"
    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            system_prompt = f.read()
    except Exception as exc:
        raise RuntimeError(f"Could not load question generation prompt: {str(exc)}") from exc

    user_prompt = f"Title: {article.get('title')}\n\nContent: {article.get('content')}"

    try:
        result = await ai_service.complete_json(
            system_prompt,
            user_prompt,
            max_tokens=2000,
            pdf_base64=article.get("pdf_base64"),
        )

        # Save to database
        jobs_repository.create({
            "article_id": str(article_id),
            "job_type": "question_generation",
            "provider": ai_service.provider,
            "model": ai_service.model,
            "status": "completed",
            "result_json": result,
            "completed_at": datetime.now(UTC).isoformat(),
        })

        return result
    except Exception as exc:
        raise to_http_error(exc) from exc
