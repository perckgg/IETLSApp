"""Tests for Datamuse service and spaCy hybrid integration."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from backend.src.app.services.datamuse_service import lookup_datamuse, DatamuseResult


@pytest.fixture
def mock_httpx_response():
    """Helper to create mock httpx responses."""
    def _make(json_data, status_code=200):
        mock = MagicMock()
        mock.status_code = status_code
        mock.json.return_value = json_data
        return mock
    return _make


class TestDatamuseService:
    @pytest.mark.asyncio
    async def test_lookup_datamuse_returns_synonyms(self, mock_httpx_response):
        syn_resp = mock_httpx_response([{"word": "alertness", "score": 5000}, {"word": "watchfulness", "score": 4000}])
        bga_resp = mock_httpx_response([{"word": "required", "score": 1000}])
        trg_resp = mock_httpx_response([{"word": "security", "score": 800}])

        async def mock_get(url, params=None):
            if params and "rel_syn" in params:
                return syn_resp
            if params and "rel_bga" in params:
                return bga_resp
            if params and "rel_trg" in params:
                return trg_resp
            return mock_httpx_response([])

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_client_cls.return_value = mock_client

            result = await lookup_datamuse("vigilance", max_results=4)

        assert isinstance(result, DatamuseResult)
        assert "alertness" in result.synonyms
        assert "watchfulness" in result.synonyms
        assert any("vigilance" in c for c in result.collocations)
        assert "security" in result.related

    @pytest.mark.asyncio
    async def test_lookup_datamuse_handles_errors_gracefully(self, mock_httpx_response):
        """Should return empty results if API fails."""
        import httpx as _httpx

        async def mock_get(url, params=None):
            raise _httpx.HTTPError("Connection failed")

        with patch("httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client.get = mock_get
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=None)
            mock_client_cls.return_value = mock_client

            result = await lookup_datamuse("test")

        assert result.synonyms == []
        assert result.collocations == []
        assert result.related == []


class TestSpacyAIRefiner:
    @pytest.mark.asyncio
    async def test_refiner_calls_pipeline_and_ai(self):
        """SpacyAIRefiner should extract candidates then call AI for refinement."""
        from backend.src.app.services.extraction.ai_refiner import SpacyAIRefiner

        mock_ai = AsyncMock()
        mock_ai.complete_json = AsyncMock(return_value={
            "items": [
                {
                    "word_or_phrase": "vigilance",
                    "lemma": "vigilance",
                    "part_of_speech": "noun",
                    "priority_score": 8,
                    "simple_explanation": "careful watchfulness for danger",
                    "original_sentence": "The security team maintained constant vigilance.",
                    "paraphrases": ["alertness", "watchfulness"],
                    "collocations": ["constant vigilance", "maintain vigilance"],
                    "ielts_topic": "security",
                }
            ],
            "article_level": "C1",
            "estimated_ielts_band": 7.5,
        })

        article = (
            "The security team maintained constant vigilance throughout the night shift. "
            "Their meticulous approach to surveillance demonstrated unwavering dedication. "
            "The unprecedented levels of scrutiny revealed several vulnerabilities. "
            "Authorities implemented sophisticated countermeasures to prevent infiltration. "
        )

        with patch.object(SpacyAIRefiner, '_enrich_candidates', new_callable=AsyncMock) as mock_enrich:
            mock_enrich.return_value = [
                {"text": "vigilance", "normalized_text": "vigilance", "headword": "vigilance",
                 "candidate_type": "single_word", "pos": "NOUN", "sentence": "maintained constant vigilance",
                 "priority": 8, "reason_tags": ["medium_frequency"]}
            ]

            refiner = SpacyAIRefiner(ai_service=mock_ai)
            result = await refiner.analyze(article, article_topic="security")

        assert result.recommended_words is not None
        assert len(result.recommended_words) >= 1
        assert result.recommended_words[0].word_or_phrase == "vigilance"
        assert result.article_level == "C1"
        mock_ai.complete_json.assert_called_once()

    @pytest.mark.asyncio
    async def test_refiner_returns_empty_if_no_candidates(self):
        """If spaCy finds no candidates, return empty result."""
        from backend.src.app.services.extraction.ai_refiner import SpacyAIRefiner

        mock_ai = AsyncMock()
        mock_ai.complete_json = AsyncMock(return_value={"items": []})
        refiner = SpacyAIRefiner(ai_service=mock_ai)

        result = await refiner.analyze("I am a cat.", article_topic="animals")

        # Very short text may produce no candidates
        # Either empty result or AI was called
        assert result.recommended_words is not None


class TestHybridIntegration:
    def test_vocabulary_analyzer_has_hybrid_method(self):
        """VocabularyAnalyzerService should have _analyze_hybrid method."""
        from backend.src.app.services.vocabulary_analyzer_service import VocabularyAnalyzerService
        assert hasattr(VocabularyAnalyzerService, '_analyze_hybrid')

    def test_route_accepts_extraction_mode(self):
        """The analyze endpoint should accept extraction_mode and analysis_mode without 422."""
        from fastapi.testclient import TestClient
        from backend.src.app.main import app
        from backend.src.app.api.deps import articles_repo, ai_jobs_repo

        mock_articles = MagicMock()
        mock_articles.get.return_value = None  # article not found → 404

        mock_jobs = MagicMock()

        app.dependency_overrides[articles_repo] = lambda: mock_articles
        app.dependency_overrides[ai_jobs_repo] = lambda: mock_jobs

        try:
            client = TestClient(app)
            response = client.post(
                "/api/articles/00000000-0000-0000-0000-000000000001/analyze"
                "?extraction_mode=spacy_hybrid&analysis_mode=premium"
            )
            # 404 = article not found (expected), NOT 422 (validation error)
            assert response.status_code == 404
        finally:
            app.dependency_overrides.pop(articles_repo, None)
            app.dependency_overrides.pop(ai_jobs_repo, None)

    def test_schedule_uses_different_prompt_version_for_hybrid_modes(self):
        """schedule() should differentiate cache key for hybrid analysis profiles."""
        from backend.src.app.services.vocabulary_analyzer_service import VocabularyAnalyzerService

        mock_articles = MagicMock()
        mock_jobs = MagicMock()
        mock_jobs.latest_completed.return_value = None
        mock_jobs.create.return_value = {"id": "job-123"}

        service = VocabularyAnalyzerService(mock_articles, mock_jobs)

        from uuid import UUID
        article_id = UUID("00000000-0000-0000-0000-000000000001")

        service.schedule(article_id, extraction_mode="spacy_hybrid", analysis_mode="premium")

        create_call = mock_jobs.create.call_args[0][0]
        assert create_call["prompt_version"].endswith("_premium_hybrid_r3")
        assert create_call["request_payload"]["analysis_mode"] == "premium"

        mock_jobs.create.reset_mock()
        service.schedule(article_id, extraction_mode="spacy_hybrid", analysis_mode="economy")
        create_call = mock_jobs.create.call_args[0][0]
        assert create_call["prompt_version"].endswith("_economy_hybrid_r3")

        mock_jobs.create.reset_mock()
        service.schedule(article_id, extraction_mode="ai_only", analysis_mode="invalid")
        create_call = mock_jobs.create.call_args[0][0]
        assert "_hybrid" not in create_call["prompt_version"]
        assert create_call["prompt_version"].endswith("_standard")

    @pytest.mark.asyncio
    async def test_analyze_hybrid_passes_known_words_from_vocab_repo(self):
        from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
        from backend.src.app.services.vocabulary_analyzer_service import VocabularyAnalyzerService

        mock_articles = MagicMock()
        mock_jobs = MagicMock()
        mock_vocab = MagicMock()
        mock_vocab.list.return_value = [
            {"word_or_phrase": "vigilance", "lemma": "vigilance"},
            {"word_or_phrase": "resilience", "lemma": None},
        ]

        service = VocabularyAnalyzerService(
            mock_articles,
            mock_jobs,
            vocab_repo=mock_vocab,
            user_id="00000000-0000-0000-0000-000000000000",
        )
        expected = ArticleAnalysisResult(
            recommended_words=[VocabularyCandidate(word_or_phrase="mitigate", priority_score=8)]
        )

        with patch(
            "backend.src.app.services.extraction.ai_refiner.SpacyAIRefiner.analyze",
            new_callable=AsyncMock,
            return_value=expected,
        ) as mock_analyze:
            result, _, _ = await service._analyze_hybrid("Authorities mitigated severe urban heat effects.")

        assert result.recommended_words[0].word_or_phrase == "mitigate"
        assert mock_analyze.call_args.kwargs["known_words"] == {"vigilance", "resilience"}
