"""AI refiner — sends spaCy-extracted top candidates + dictionary data to AI for context-aware enrichment.

This is the "hybrid" mode: spaCy extracts candidates locally, then AI refines only the top ones.
Uses significantly fewer tokens than sending the full article to AI.
"""

import asyncio
from typing import Any

from backend.src.app.models.ai import ArticleAnalysisResult, VocabularyCandidate
from backend.src.app.db.repositories.dictionary_repo import DictionaryRepository
from backend.src.app.services.ai_provider_service import AIProviderService
from backend.src.app.services.datamuse_service import DatamuseResult, lookup_datamuse
from backend.src.app.services.dictionary_service import DictionaryApiDevProvider, DictionaryService
from backend.src.app.services.extraction.candidate_schema import Candidate
from backend.src.app.services.extraction.pipeline import SpacyExtractionPipeline

REFINE_SYSTEM_PROMPT = "Return minified JSON only. No markdown. No explanation outside JSON."
REFINE_MODE_INSTRUCTIONS = {
    "economy": (
        "Economy mode: use the provided candidates only. Keep 10-16 high-confidence items. "
        "Prefer clearly useful IELTS vocabulary and avoid marginal picks."
    ),
    "standard": (
        "Standard mode: keep a balanced useful list. Include important topic collocations, "
        "academic nouns, verbs, adjectives, adverbs, and phrase-level items when present."
    ),
    "premium": (
        "Premium mode: re-rank deeply for learning value. Keep up to the target count when relevant. "
        "Do not drop context-important collocations or topic phrases such as economic consequences. "
        "Include nuanced IELTS B1-C2 terms across parts of speech, with stronger paraphrases and collocations."
    ),
}
REFINE_MODE_MAX_TOKENS = {
    "economy": 4096,
    "standard": 6144,
    "premium": 8192,
}

REFINE_USER_TEMPLATE = """You are an IELTS Reading vocabulary coach.

For each candidate below, provide context-aware refinement.

Candidates extracted from an article about "{topic}":

{candidates_json}

Target output count: keep up to {target_count} useful items when the candidates are genuinely relevant.

Analysis profile:
{mode_instructions}

For each candidate, return:
{{
  "items": [
    {{
      "word_or_phrase": "the candidate text",
      "lemma": "normalized lemma",
      "part_of_speech": "noun/verb/adj/adv/phrase",
      "priority_score": 1-10,
      "simple_explanation": "meaning in this context, max 12 words",
      "original_sentence": "sentence from article, max 18 words",
      "paraphrases": ["max 2 IELTS paraphrases"],
      "collocations": ["max 2 useful collocations"],
      "ielts_topic": "topic tag"
    }}
  ],
  "article_level": "B2/C1/etc",
  "estimated_ielts_band": 7.0
}}

Hard constraints:
- Return minified JSON with no indentation or line breaks.
- simple_explanation: max 12 words, context-specific meaning.
- original_sentence: max 18 words. Use a short exact excerpt from the article.
- paraphrases: max 2 items useful for IELTS Reading.
- collocations: max 2 items.
- Only keep candidates genuinely useful for IELTS Reading learners.
- Do not drop context-important collocations or topic words only because they are familiar.
- Remove candidates that are too basic (A1-A2), malformed, or too obscure.
- Return compact JSON only.
"""


class SpacyAIRefiner:
    """Hybrid pipeline: spaCy local extraction → AI refinement of top candidates."""

    def __init__(self, ai_service: AIProviderService | None = None, supabase_client: Any | None = None):
        self.pipeline = SpacyExtractionPipeline()
        self.ai_service = ai_service or AIProviderService()
        self.dict_provider = DictionaryApiDevProvider()
        self.dict_service = None
        if supabase_client is not None:
            repo = DictionaryRepository(supabase_client)
            self.dict_service = DictionaryService(repo, self.dict_provider)

    async def analyze(
        self,
        article_text: str,
        article_topic: str | None = None,
        known_words: set[str] | None = None,
        max_candidates: int = 15,
        analysis_mode: str = "standard",
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        """Full hybrid flow: spaCy extract → dictionary enrich → AI refine."""

        # Step 1: spaCy extraction + scoring
        from anyio.to_thread import run_sync
        from functools import partial
        candidates = await run_sync(
            partial(
                self.pipeline.extract_candidates,
                text=article_text,
                article_topic=article_topic,
                known_words=known_words,
                max_candidates=max_candidates,
            )
        )

        if not candidates:
            return ArticleAnalysisResult(recommended_words=[])

        # Step 2: Enrich with dictionary/datamuse data (best effort)
        enriched = await self._enrich_candidates(candidates)

        # Step 3: AI refinement with minimal context
        return await self._ai_refine(enriched, article_topic or "general", analysis_mode=analysis_mode, pdf_base64=pdf_base64)

    async def _enrich_single(self, c: Candidate) -> dict[str, Any]:
        headword = c.lemma or c.normalized_text.split()[-1]
        entry: dict[str, Any] = {
            "text": c.text,
            "normalized_text": c.normalized_text,
            "headword": headword,
            "candidate_type": c.candidate_type,
            "pos": c.pos,
            "sentence": c.sentence,
            "priority": round(c.final_priority_score),
            "reason_tags": c.reason_tags,
        }

        # Dictionary lookup (best effort, don't fail pipeline)
        try:
            if self.dict_service is not None:
                result = await self.dict_service.lookup(headword)
                raw = result.raw
            else:
                raw = await self.dict_provider.lookup(headword)
            if isinstance(raw, list) and raw:
                first = raw[0]
                meanings = first.get("meanings", [])
                defs = []
                syns = []
                for m in meanings[:2]:
                    for d in m.get("definitions", [])[:2]:
                        if d.get("definition"):
                            defs.append(d["definition"])
                        syns.extend(d.get("synonyms", [])[:3])
                entry["dictionary_definitions"] = defs[:3]
                entry["dictionary_synonyms"] = syns[:5]
        except Exception:
            pass

        # Datamuse (best effort)
        try:
            dm: DatamuseResult = await lookup_datamuse(headword, max_results=4)
            if dm.synonyms:
                entry.setdefault("dictionary_synonyms", [])
                for s in dm.synonyms:
                    if s not in entry["dictionary_synonyms"]:
                        entry["dictionary_synonyms"].append(s)
            if dm.collocations:
                entry["datamuse_collocations"] = dm.collocations[:3]
        except Exception:
            pass

        return entry

    async def _enrich_candidates(self, candidates: list[Candidate]) -> list[dict[str, Any]]:
        """Enrich each candidate with dictionary definitions and Datamuse synonyms."""
        sem = asyncio.Semaphore(15)  # limit concurrency to 15 concurrent requests

        async def worker(c: Candidate):
            async with sem:
                return await self._enrich_single(c)

        tasks = [worker(c) for c in candidates]
        return list(await asyncio.gather(*tasks))

    async def _ai_refine(
        self,
        enriched: list[dict[str, Any]],
        topic: str,
        analysis_mode: str = "standard",
        pdf_base64: str | None = None,
    ) -> ArticleAnalysisResult:
        """Send enriched candidates to AI for context-aware refinement."""
        import json

        mode = analysis_mode if analysis_mode in REFINE_MODE_INSTRUCTIONS else "standard"

        # Build compact candidate JSON for AI (only essential fields)
        compact_items = []
        for item in enriched:
            compact = {
                "text": item["text"],
                "headword": item.get("headword", item["text"]),
                "type": item["candidate_type"],
                "sentence": item["sentence"][:110],
                "priority": item.get("priority", 5),
            }
            if item.get("dictionary_definitions"):
                compact["definitions"] = [definition[:90] for definition in item["dictionary_definitions"][:1]]
            if item.get("dictionary_synonyms"):
                compact["synonyms"] = item["dictionary_synonyms"][:3]
            compact_items.append(compact)

        prompt = REFINE_USER_TEMPLATE.format(
            topic=topic,
            candidates_json=json.dumps(compact_items, ensure_ascii=False, separators=(",", ":")),
            target_count=len(compact_items),
            mode_instructions=REFINE_MODE_INSTRUCTIONS[mode],
        )

        raw = await self.ai_service.complete_json(
            system_prompt=REFINE_SYSTEM_PROMPT,
            user_prompt=prompt,
            max_tokens=REFINE_MODE_MAX_TOKENS[mode],
            pdf_base64=pdf_base64,
        )

        return self._parse_refine_response(raw)

    def _parse_refine_response(self, raw: dict[str, Any]) -> ArticleAnalysisResult:
        """Parse AI response into ArticleAnalysisResult."""
        items = raw.get("items") or raw.get("recommended_words") or []
        if isinstance(items, list):
            words = []
            for item in items:
                try:
                    words.append(VocabularyCandidate(
                        word_or_phrase=item.get("word_or_phrase") or item.get("text", ""),
                        lemma=item.get("lemma"),
                        part_of_speech=item.get("part_of_speech") or item.get("pos"),
                        priority_score=item.get("priority_score") or item.get("priority", 5),
                        simple_explanation=item.get("simple_explanation") or item.get("meaning_in_context"),
                        original_sentence=item.get("original_sentence") or item.get("sentence"),
                        paraphrases=item.get("paraphrases", [])[:3],
                        collocations=item.get("collocations", [])[:2],
                        ielts_topic=item.get("ielts_topic"),
                    ))
                except Exception:
                    continue
            return ArticleAnalysisResult(
                article_level=raw.get("article_level"),
                estimated_ielts_band=raw.get("estimated_ielts_band"),
                recommended_words=words,
            )
        return ArticleAnalysisResult(recommended_words=[])
