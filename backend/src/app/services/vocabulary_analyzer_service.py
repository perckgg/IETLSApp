import asyncio
import json
import logging
from uuid import UUID

from pydantic import ValidationError

from backend.src.app.core.config import get_settings
from backend.src.app.core.constants import (
    COHERE_PROVIDER,
    DEFAULT_PROMPT_VERSION,
    GEMINI_PROVIDER,
    GROQ_PROVIDER,
    HUGGINGFACE_PROVIDER,
    OPENROUTER_PROVIDER,
    VOCABULARY_JOB_TYPE,
)
from backend.src.app.db.repositories.ai_jobs_repo import AIJobsRepository
from backend.src.app.db.repositories.articles_repo import ArticlesRepository
from backend.src.app.db.repositories.vocabulary_repo import VocabularyRepository
from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
from backend.src.app.services.ai_provider_service import AIProviderService, TransientAIProviderError
from backend.src.app.services.analysis import (
    BUDGET_CHUNK_CHAR_MAX,
    BUDGET_CHUNK_CHAR_TARGET,
    COLLOCATION_LIMIT,
    COMPACT_VOCAB_SYSTEM_PROMPT,
    EXAMPLE_LIMIT,
    MEANING_WORD_LIMIT,
    OPENROUTER_CHUNK_CHAR_MAX,
    OPENROUTER_CHUNK_CHAR_TARGET,
    OPENROUTER_CHUNK_SYSTEM_PROMPT,
    OPENROUTER_MIN_SPLIT_CHARS,
    PARAPHRASE_LIMIT,
    PROMPT_PATH,
    RICH_GROQ_MODELS,
    SENTENCE_WORD_LIMIT,
    budget_chunk_item_count_label,
    build_compact_vocab_prompt,
    build_openrouter_chunk_prompt,
    build_terms_only_prompt,
    chunk_article_text,
    coerce_string_list,
    compact_candidate,
    compact_string_list,
    get_prompt_template,
    has_lexical_spread,
    is_low_quality_result,
    is_lower_quality,
    maximum_candidate_target,
    merge_chunk_results,
    minimum_candidate_target,
    normalize_compact_analysis,
    normalize_openrouter_analysis,
    normalized_candidate_key,
    openrouter_chunk_item_count_label,
    openrouter_item_count_label,
    should_use_budget_analysis,
    split_long_paragraph,
    trim_words,
)
from backend.src.app.utils.text_processing import count_words, truncate_for_ai
from backend.src.app.utils.time_utils import iso_now

BUDGET_MAX_TOKENS = 2400
DEFAULT_ANALYSIS_MODE = "standard"
ANALYSIS_MODE_SETTINGS = {
    "economy": {
        "prompt_suffix": "economy_hybrid_r3",
        "max_candidates": 12,
        "allow_ai_fallback": False,
    },
    "standard": {
        "prompt_suffix": "standard_hybrid_r3",
        "max_candidates": 22,
        "allow_ai_fallback": True,
    },
    "premium": {
        "prompt_suffix": "premium_hybrid_r3",
        "max_candidates": 36,
        "allow_ai_fallback": True,
    },
}
logger = logging.getLogger(__name__)

__all__ = [
    "ANALYSIS_MODE_SETTINGS",
    "BUDGET_CHUNK_CHAR_MAX",
    "BUDGET_CHUNK_CHAR_TARGET",
    "BUDGET_MAX_TOKENS",
    "COLLOCATION_LIMIT",
    "COMPACT_VOCAB_SYSTEM_PROMPT",
    "DEFAULT_ANALYSIS_MODE",
    "EXAMPLE_LIMIT",
    "MEANING_WORD_LIMIT",
    "OPENROUTER_CHUNK_CHAR_MAX",
    "OPENROUTER_CHUNK_CHAR_TARGET",
    "OPENROUTER_CHUNK_SYSTEM_PROMPT",
    "OPENROUTER_MIN_SPLIT_CHARS",
    "PARAPHRASE_LIMIT",
    "PROMPT_PATH",
    "RICH_GROQ_MODELS",
    "SENTENCE_WORD_LIMIT",
    "VocabularyAnalyzerService",
    "budget_chunk_item_count_label",
    "build_compact_vocab_prompt",
    "build_openrouter_chunk_prompt",
    "build_prompt_version",
    "build_terms_only_prompt",
    "chunk_article_text",
    "coerce_string_list",
    "compact_candidate",
    "compact_string_list",
    "get_prompt_template",
    "has_lexical_spread",
    "is_low_quality_result",
    "is_lower_quality",
    "maximum_candidate_target",
    "merge_chunk_results",
    "minimum_candidate_target",
    "normalize_analysis_mode",
    "normalize_compact_analysis",
    "normalize_openrouter_analysis",
    "normalized_candidate_key",
    "openrouter_chunk_item_count_label",
    "openrouter_item_count_label",
    "should_use_budget_analysis",
    "split_long_paragraph",
    "trim_words",
]


def normalize_analysis_mode(value: str | None) -> str:
    mode = (value or DEFAULT_ANALYSIS_MODE).strip().lower()
    if mode in ANALYSIS_MODE_SETTINGS:
        return mode
    return DEFAULT_ANALYSIS_MODE


def build_prompt_version(extraction_mode: str, analysis_mode: str) -> str:
    normalized_mode = normalize_analysis_mode(analysis_mode)
    if extraction_mode == "spacy_hybrid":
        return f"{DEFAULT_PROMPT_VERSION}_{ANALYSIS_MODE_SETTINGS[normalized_mode]['prompt_suffix']}"
    return f"{DEFAULT_PROMPT_VERSION}_{normalized_mode}"


class VocabularyAnalyzerService:
    def __init__(
        self,
        articles_repo: ArticlesRepository,
        ai_jobs_repo: AIJobsRepository,
        ai_service: AIProviderService | None = None,
        vocab_repo: VocabularyRepository | None = None,
        user_id: str | None = None,
    ) -> None:
        self.articles_repo = articles_repo
        self.ai_jobs_repo = ai_jobs_repo
        self.ai_service = ai_service or AIProviderService()
        self.vocab_repo = vocab_repo
        self.user_id = user_id
        self.settings = get_settings()

    def schedule(
        self,
        article_id: UUID,
        force: bool = False,
        provider: str = GROQ_PROVIDER,
        model: str | None = None,
        extraction_mode: str = "ai_only",
        analysis_mode: str = DEFAULT_ANALYSIS_MODE,
    ) -> dict:
        ai_service = AIProviderService(provider=provider, model=model)
        normalized_mode = normalize_analysis_mode(analysis_mode)
        prompt_version = build_prompt_version(extraction_mode, normalized_mode)
        if not force:
            cached = self.ai_jobs_repo.latest_completed(
                article_id=article_id,
                job_type=VOCABULARY_JOB_TYPE,
                provider=ai_service.provider,
                model=ai_service.model,
                prompt_version=prompt_version,
            )
            if cached:
                count = len((cached.get("result_json") or {}).get("recommended_words", []))
                return {
                    "id": cached["id"],
                    "article_id": str(article_id),
                    "status": "completed",
                    "message": "Using cached AI analysis.",
                    "candidates_count": count,
                }

        job = self.ai_jobs_repo.create(
            {
                "article_id": str(article_id),
                "job_type": VOCABULARY_JOB_TYPE,
                "provider": ai_service.provider,
                "model": ai_service.model,
                "status": "pending",
                "prompt_version": prompt_version,
                "request_payload": {
                    "force": force,
                    "provider": ai_service.provider,
                    "model": ai_service.model,
                    "extraction_mode": extraction_mode,
                    "analysis_mode": normalized_mode,
                },
            }
        )
        return {
            "id": job["id"],
            "article_id": str(article_id),
            "status": "pending",
            "message": "AI analysis job scheduled successfully.",
        }

    async def run_job(
        self,
        job_id: UUID | str,
        article_id: UUID | str,
        provider: str = GROQ_PROVIDER,
        model: str | None = None,
        extraction_mode: str = "ai_only",
        analysis_mode: str = DEFAULT_ANALYSIS_MODE,
    ) -> None:
        from anyio.to_thread import run_sync

        article = await run_sync(self.articles_repo.get, article_id)
        if not article:
            await run_sync(self.ai_jobs_repo.update, job_id, {"status": "failed", "error_message": "Article not found."})
            return
        try:
            await run_sync(self.ai_jobs_repo.update, job_id, {"status": "running"})
            normalized_mode = normalize_analysis_mode(analysis_mode)

            if extraction_mode == "spacy_hybrid":
                result, actual_provider, actual_model = await self._analyze_hybrid(
                    article["content"],
                    provider=provider,
                    model=model,
                    article_topic=article.get("topic") or article.get("title"),
                    analysis_mode=normalized_mode,
                    pdf_base64=article.get("pdf_base64"),
                )
            else:
                result, actual_provider, actual_model = await self._analyze(
                    article["content"],
                    provider=provider,
                    model=model,
                    pdf_base64=article.get("pdf_base64"),
                )

            candidates = [self._candidate_to_row(candidate) for candidate in result.recommended_words]
            count = await run_sync(self.ai_jobs_repo.replace_candidates, article_id, candidates)
            await run_sync(
                self.articles_repo.update,
                article_id,
                {
                    "level_label": result.article_level,
                    "estimated_ielts_band": result.estimated_ielts_band,
                },
            )
            await run_sync(
                self.ai_jobs_repo.update,
                job_id,
                {
                    "status": "completed",
                    "provider": actual_provider,
                    "model": actual_model,
                    "result_json": result.model_dump(mode="json"),
                    "completed_at": iso_now(),
                },
            )
            if count == 0:
                await run_sync(self.ai_jobs_repo.update, job_id, {"error_message": "Analysis completed with no candidates."})
        except Exception as exc:
            error_message = str(exc)[:1000]
            if isinstance(exc, json.JSONDecodeError):
                error_message = (
                    "AI provider returned malformed JSON. Try a stronger/faster model, "
                    "or run Analyze again."
                )
            await run_sync(
                self.ai_jobs_repo.update,
                job_id,
                {
                    "status": "failed",
                    "error_message": error_message,
                    "completed_at": iso_now(),
                },
            )

    async def _analyze(
        self,
        article_text: str,
        provider: str = GROQ_PROVIDER,
        model: str | None = None,
        pdf_base64: str | None = None,
    ) -> tuple[ArticleAnalysisResult, str, str]:
        template = get_prompt_template()
        text = truncate_for_ai(article_text, self.settings.max_article_chars_for_ai)
        word_count = count_words(text)
        ai_service = AIProviderService(provider=provider, model=model)
        try:
            result = await self._run_provider_analysis(ai_service, template, text, word_count, pdf_base64=pdf_base64)
        except TransientAIProviderError as exc:
            fallback = await self._try_fallback_analysis(ai_service, template, text, word_count, pdf_base64=pdf_base64)
            if fallback:
                return fallback
            raise exc

        if is_low_quality_result(result, word_count):
            result = await self._run_provider_analysis(
                ai_service, template, text, word_count, quality_retry=True, pdf_base64=pdf_base64
            )

        if is_low_quality_result(result, word_count):
            fallback = await self._try_fallback_analysis(ai_service, template, text, word_count, pdf_base64=pdf_base64)
            if fallback and not is_lower_quality(fallback[0], result, word_count):
                return fallback

        return result, ai_service.provider, ai_service.model

    async def _analyze_hybrid(
        self,
        article_text: str,
        provider: str = GROQ_PROVIDER,
        model: str | None = None,
        article_topic: str | None = None,
        analysis_mode: str = DEFAULT_ANALYSIS_MODE,
        pdf_base64: str | None = None,
    ) -> tuple[ArticleAnalysisResult, str, str]:
        """Hybrid pipeline: spaCy local extraction -> dictionary enrichment -> AI refinement."""
        from backend.src.app.services.extraction.ai_refiner import SpacyAIRefiner

        ai_service = AIProviderService(provider=provider, model=model)
        text = truncate_for_ai(article_text, self.settings.max_article_chars_for_ai)
        normalized_mode = normalize_analysis_mode(analysis_mode)
        mode_settings = ANALYSIS_MODE_SETTINGS[normalized_mode]

        known_words: set[str] | None = None
        if self.vocab_repo is not None and self.user_id:
            try:
                rows = self.vocab_repo.list(user_id=self.user_id, limit=1000)
                known_words = {
                    str(row.get("lemma") or row.get("word_or_phrase") or "").strip().lower()
                    for row in rows
                    if row.get("word_or_phrase") or row.get("lemma")
                }
                known_words.discard("")
            except Exception as exc:
                logger.warning("Could not load known words for hybrid filter: %s", exc)
                known_words = None

        refiner = SpacyAIRefiner(ai_service=ai_service, supabase_client=self.articles_repo.client)
        result = await refiner.analyze(
            article_text=text,
            article_topic=article_topic,
            known_words=known_words,
            max_candidates=mode_settings["max_candidates"],
            analysis_mode=normalized_mode,
            pdf_base64=pdf_base64,
        )

        if not result.recommended_words and mode_settings["allow_ai_fallback"]:
            logger.warning("Hybrid analysis produced no candidates, falling back to ai_only.")
            return await self._analyze(article_text, provider=provider, model=model, pdf_base64=pdf_base64)

        return result, ai_service.provider, ai_service.model

    async def _try_fallback_analysis(
        self,
        current_service: AIProviderService,
        template: str,
        text: str,
        word_count: int,
        pdf_base64: str | None = None,
    ) -> tuple[ArticleAnalysisResult, str, str] | None:
        for fallback_service in self._fallback_services(current_service.provider):
            try:
                fallback_result = await self._run_provider_analysis(
                    fallback_service,
                    template,
                    text,
                    word_count,
                    quality_retry=True,
                    pdf_base64=pdf_base64,
                )
            except TransientAIProviderError:
                continue
            return fallback_result, fallback_service.provider, fallback_service.model
        return None

    def _fallback_services(self, current_provider: str) -> list[AIProviderService]:
        candidates: list[tuple[str, str, bool]] = [
            (GROQ_PROVIDER, self.settings.groq_model, self.settings.groq_is_configured),
            (GEMINI_PROVIDER, self.settings.gemini_model, self.settings.gemini_is_configured),
            (COHERE_PROVIDER, self.settings.cohere_model, self.settings.cohere_is_configured),
            (HUGGINGFACE_PROVIDER, self.settings.huggingface_model, self.settings.huggingface_is_configured),
            (OPENROUTER_PROVIDER, self.settings.openrouter_model, self.settings.openrouter_is_configured),
        ]
        return [
            AIProviderService(provider=provider, model=model)
            for provider, model, configured in candidates
            if configured and provider != current_provider
        ]

    async def _run_provider_analysis(
        self,
        ai_service: AIProviderService,
        template: str,
        text: str,
        word_count: int,
        quality_retry: bool = False,
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        if should_use_budget_analysis(ai_service):
            return await self._run_budget_analysis(
                ai_service, text, word_count, quality_retry=quality_retry, pdf_base64=pdf_base64
            )
        return await self._run_analysis(
            ai_service, template, text, quality_retry=quality_retry, pdf_base64=pdf_base64
        )

    async def _run_budget_analysis(
        self,
        ai_service: AIProviderService,
        text: str,
        word_count: int,
        quality_retry: bool = False,
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        chunks = chunk_article_text(text, BUDGET_CHUNK_CHAR_TARGET, BUDGET_CHUNK_CHAR_MAX)
        if not chunks:
            return ArticleAnalysisResult(recommended_words=[])
        logger.info(
            "Budget vocabulary analysis provider=%s model=%s chunks=%s chars=%s quality_retry=%s",
            ai_service.provider,
            ai_service.model,
            len(chunks),
            len(text),
            quality_retry,
        )
        semaphore = asyncio.Semaphore(1 if ai_service.provider == GEMINI_PROVIDER else 3)

        async def process_chunk(index: int, chunk: str) -> list[ArticleAnalysisResult]:
            async with semaphore:
                return await self._run_budget_chunk_with_split(
                    ai_service,
                    chunk,
                    chunk_index=index,
                    chunk_count=len(chunks),
                    quality_retry=quality_retry,
                    item_count_label=budget_chunk_item_count_label(
                        word_count, len(chunks), quality_retry=quality_retry
                    ),
                    pdf_base64=pdf_base64,
                )

        chunk_results = await asyncio.gather(*(process_chunk(idx, c) for idx, c in enumerate(chunks, start=1)))
        results = [item for group in chunk_results for item in group]
        return merge_chunk_results(results, word_count)

    async def _run_budget_chunk_with_split(
        self,
        ai_service: AIProviderService,
        text: str,
        chunk_index: int,
        chunk_count: int,
        quality_retry: bool,
        item_count_label: str,
        pdf_base64: str | None = None,
    ) -> list[ArticleAnalysisResult]:
        try:
            return [
                await self._run_budget_chunk_analysis(
                    ai_service,
                    text,
                    chunk_index=chunk_index,
                    chunk_count=chunk_count,
                    quality_retry=quality_retry,
                    item_count_label=item_count_label,
                    pdf_base64=pdf_base64,
                )
            ]
        except TransientAIProviderError:
            if len(text) <= OPENROUTER_MIN_SPLIT_CHARS:
                raise
            smaller_chunks = chunk_article_text(
                text,
                target_chars=max(OPENROUTER_MIN_SPLIT_CHARS, len(text) // 2),
                max_chars=max(OPENROUTER_MIN_SPLIT_CHARS, len(text) // 2 + 300),
            )
            sub_results = await asyncio.gather(
                *(
                    self._run_budget_chunk_with_split(
                        ai_service,
                        sub_chunk,
                        chunk_index=sub_index,
                        chunk_count=len(smaller_chunks),
                        quality_retry=True,
                        item_count_label=budget_chunk_item_count_label(
                            count_words(text),
                            len(smaller_chunks),
                            quality_retry=True,
                        ),
                        pdf_base64=pdf_base64,
                    )
                    for sub_index, sub_chunk in enumerate(smaller_chunks, start=1)
                )
            )
            return [item for group in sub_results for item in group]

    async def _run_budget_chunk_analysis(
        self,
        ai_service: AIProviderService,
        text: str,
        chunk_index: int,
        chunk_count: int,
        quality_retry: bool = False,
        item_count_label: str | None = None,
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        try:
            raw = await ai_service.complete_json(
                system_prompt=COMPACT_VOCAB_SYSTEM_PROMPT,
                user_prompt=build_compact_vocab_prompt(
                    text,
                    chunk_index,
                    chunk_count,
                    quality_retry=quality_retry,
                    item_count_label=item_count_label,
                ),
                max_tokens=BUDGET_MAX_TOKENS,
                pdf_base64=pdf_base64,
            )
            return normalize_compact_analysis(raw)
        except (json.JSONDecodeError, ValidationError):
            raw = await ai_service.complete_json(
                system_prompt=COMPACT_VOCAB_SYSTEM_PROMPT,
                user_prompt=build_terms_only_prompt(
                    text,
                    chunk_index,
                    chunk_count,
                    item_count_label="6-10" if quality_retry else "5-8",
                ),
                max_tokens=900,
                pdf_base64=pdf_base64,
            )
            return normalize_compact_analysis(raw)

    async def _run_chunked_analysis(
        self,
        ai_service: AIProviderService,
        text: str,
        word_count: int,
        quality_retry: bool = False,
    ) -> ArticleAnalysisResult:
        chunks = chunk_article_text(text, OPENROUTER_CHUNK_CHAR_TARGET, OPENROUTER_CHUNK_CHAR_MAX)
        logger.info(
            "OpenRouter vocabulary analysis using %s chunk(s), %s chars, quality_retry=%s",
            len(chunks),
            len(text),
            quality_retry,
        )
        semaphore = asyncio.Semaphore(1 if ai_service.provider == GEMINI_PROVIDER else 3)

        async def process_chunk(index: int, chunk: str) -> list[ArticleAnalysisResult]:
            async with semaphore:
                item_count_label = openrouter_chunk_item_count_label(
                    word_count,
                    len(chunks),
                    quality_retry=quality_retry,
                )
                return await self._run_openrouter_chunk_with_split(
                    ai_service,
                    chunk,
                    chunk_index=index,
                    chunk_count=len(chunks),
                    quality_retry=quality_retry,
                    item_count_label=item_count_label,
                )

        chunk_results = await asyncio.gather(*(process_chunk(idx, c) for idx, c in enumerate(chunks, start=1)))
        results = [item for group in chunk_results for item in group]
        return merge_chunk_results(results, word_count)

    async def _run_openrouter_chunk_with_split(
        self,
        ai_service: AIProviderService,
        text: str,
        chunk_index: int,
        chunk_count: int,
        quality_retry: bool,
        item_count_label: str,
    ) -> list[ArticleAnalysisResult]:
        try:
            return [
                await self._run_openrouter_chunk_analysis(
                    ai_service,
                    text,
                    chunk_index=chunk_index,
                    chunk_count=chunk_count,
                    quality_retry=quality_retry,
                    item_count_label=item_count_label,
                )
            ]
        except TransientAIProviderError:
            if len(text) <= OPENROUTER_MIN_SPLIT_CHARS:
                raise
            logger.info(
                "OpenRouter chunk %s/%s timed out; splitting %s chars into smaller chunks.",
                chunk_index,
                chunk_count,
                len(text),
            )
            smaller_chunks = chunk_article_text(
                text,
                target_chars=max(OPENROUTER_MIN_SPLIT_CHARS, len(text) // 2),
                max_chars=max(OPENROUTER_MIN_SPLIT_CHARS, len(text) // 2 + 300),
            )
            sub_results = await asyncio.gather(
                *(
                    self._run_openrouter_chunk_with_split(
                        ai_service,
                        sub_chunk,
                        chunk_index=sub_index,
                        chunk_count=len(smaller_chunks),
                        quality_retry=True,
                        item_count_label=openrouter_chunk_item_count_label(
                            count_words(text),
                            len(smaller_chunks),
                            quality_retry=True,
                        ),
                    )
                    for sub_index, sub_chunk in enumerate(smaller_chunks, start=1)
                )
            )
            return [item for group in sub_results for item in group]

    async def _run_openrouter_chunk_analysis(
        self,
        ai_service: AIProviderService,
        text: str,
        chunk_index: int,
        chunk_count: int,
        quality_retry: bool = False,
        item_count_label: str | None = None,
    ) -> ArticleAnalysisResult:
        prompt = build_openrouter_chunk_prompt(
            text,
            chunk_index,
            chunk_count,
            quality_retry=quality_retry,
            item_count_label=item_count_label,
            minimal=True,
        )
        try:
            raw = await ai_service.complete_json(
                system_prompt=OPENROUTER_CHUNK_SYSTEM_PROMPT,
                user_prompt=prompt,
            )
            return normalize_openrouter_analysis(raw)
        except (json.JSONDecodeError, ValidationError):
            raw = await ai_service.complete_json(
                system_prompt=OPENROUTER_CHUNK_SYSTEM_PROMPT,
                user_prompt=build_openrouter_chunk_prompt(
                    text,
                    chunk_index,
                    chunk_count,
                    quality_retry=True,
                    minimal=True,
                    item_count_label="8-12",
                ),
            )
            return normalize_openrouter_analysis(raw)

    @staticmethod
    async def _run_analysis(
        ai_service: AIProviderService,
        template: str,
        text: str,
        quality_retry: bool = False,
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        prompt = template.replace("{{TARGET_BAND}}", "8.5").replace("{{ARTICLE_TEXT}}", text)
        if quality_retry:
            prompt += (
                "\n\nQuality correction: your response must not be sparse. Re-scan the passage and include "
                "a balanced B1-C2 set with verbs, phrasal verbs, adjectives, adverbs, participles, "
                "collocations, and nouns. Do not return an empty or noun-only list when the passage contains "
                "learnable items."
            )
        raw = await ai_service.complete_json(
            system_prompt="Return valid JSON only. Do not include markdown fences.",
            user_prompt=prompt,
            pdf_base64=pdf_base64,
        )
        return ArticleAnalysisResult.model_validate(raw)

    @staticmethod
    def _candidate_to_row(candidate: VocabularyCandidate) -> dict:
        candidate = compact_candidate(candidate)
        data = candidate.model_dump(
            mode="json",
            exclude={"id", "article_id", "created_at", "cefr_level", "item_type"},
        )
        details = []
        if candidate.cefr_level:
            details.append(f"CEFR: {candidate.cefr_level}")
        if candidate.item_type:
            details.append(f"Type: {candidate.item_type}")
        if details:
            reason = data.get("reason") or ""
            data["reason"] = " | ".join([*details, reason]).strip(" |")
        return data
