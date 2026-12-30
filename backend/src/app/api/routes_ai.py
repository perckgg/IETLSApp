from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends

from backend.src.app.api.deps import get_current_user_id, to_http_error
from backend.src.app.models.ai import (
    ExplainSentenceRequest,
    ExplainVocabularyRequest,
    GenerateExamplesRequest,
    ParaphraseRequest,
    SimplifyParagraphRequest,
    WritingFeedbackRequest,
)
from backend.src.app.services.ai_provider_service import AIProviderService

router = APIRouter(prefix="/ai", tags=["ai"])
PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"


@lru_cache(maxsize=None)
def load_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


@router.get("/models")
def models(user_id: str = Depends(get_current_user_id)) -> dict:
    return AIProviderService().configured_models()


@router.post("/explain-sentence")
async def explain_sentence(
    request: ExplainSentenceRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = (
            load_prompt("sentence_explanation_prompt.md")
            .replace("{{SENTENCE}}", request.sentence)
            .replace("{{CONTEXT}}", request.context or "")
        )
        return await AIProviderService(provider=provider, model=model).complete_json("Return valid JSON only.", prompt)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/explain-vocabulary")
async def explain_vocabulary(
    request: ExplainVocabularyRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = (
            load_prompt("vocabulary_explanation_prompt.md")
            .replace("{{TEXT}}", request.text)
            .replace("{{SENTENCE}}", request.sentence or "")
            .replace("{{CONTEXT}}", request.context or "")
        )
        return await AIProviderService(provider=provider, model=model).complete_json(
            "Return valid JSON only.",
            prompt,
            max_tokens=900,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/generate-examples")
async def generate_examples(
    request: GenerateExamplesRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = (
            load_prompt("example_generation_prompt.md")
            .replace("{{WORD_OR_PHRASE}}", request.word_or_phrase)
            .replace("{{CONTEXT}}", request.context or "")
        )
        return await AIProviderService(provider=provider, model=model).complete_json("Return valid JSON only.", prompt)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/paraphrases")
async def paraphrases(
    request: ParaphraseRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = (
            load_prompt("paraphrase_prompt.md")
            .replace("{{TEXT}}", request.text)
            .replace("{{CONTEXT}}", request.context or "")
        )
        return await AIProviderService(provider=provider, model=model).complete_json("Return valid JSON only.", prompt)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/simplify-paragraph")
async def simplify_paragraph(
    request: SimplifyParagraphRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = load_prompt("simplify_paragraph_prompt.md").replace("{{PARAGRAPH}}", request.paragraph)
        return await AIProviderService(provider=provider, model=model).complete_json("Return valid JSON only.", prompt)
    except Exception as exc:
        raise to_http_error(exc) from exc


@router.post("/writing-feedback")
async def writing_feedback(
    request: WritingFeedbackRequest,
    provider: str = "groq",
    model: str | None = None,
    user_id: str = Depends(get_current_user_id),
) -> dict:
    try:
        prompt = (
            load_prompt("writing_feedback_prompt.md")
            .replace("{{TASK_TYPE}}", request.task_type)
            .replace("{{PROMPT_QUESTION}}", request.prompt_question or "General IELTS Writing task")
            .replace("{{ESSAY}}", request.essay)
        )
        return await AIProviderService(provider=provider, model=model).complete_json(
            "Return valid JSON only.",
            prompt,
            max_tokens=1800,
        )
    except Exception as exc:
        raise to_http_error(exc) from exc
