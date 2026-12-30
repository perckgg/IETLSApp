"""Orchestrates the full spaCy-based candidate extraction pipeline.

Flow: text → spaCy parse → extract candidates → phrase match → score → top-K select
"""

from backend.src.app.services.extraction.candidate_extractor import CandidateExtractor, get_nlp
from backend.src.app.services.extraction.candidate_schema import Candidate
from backend.src.app.services.extraction.phrase_matcher_service import PhraseMatcherService
from backend.src.app.services.extraction.word_scorer import compute_scores, select_top_candidates


class SpacyExtractionPipeline:
    def __init__(self):
        self.nlp = get_nlp()
        self.extractor = CandidateExtractor(nlp=self.nlp)
        self.phrase_matcher = PhraseMatcherService(nlp=self.nlp)

    def extract_candidates(
        self,
        text: str,
        article_id: str | None = None,
        article_topic: str | None = None,
        known_words: set[str] | None = None,
        max_candidates: int = 24,
    ) -> list[Candidate]:
        """Full pipeline: extract → phrase match → score → select top-K."""
        doc = self.nlp(text)
        sent_index_map = {sent.start: idx for idx, sent in enumerate(doc.sents)}

        # Step 1: Rule-based extraction (reusing the pre-parsed doc)
        candidates = self.extractor.extract_from_doc(doc, article_id=article_id, article_topic=article_topic)

        # Step 2: Phrase list matching (adds idioms, academic phrases, etc.)
        phrase_candidates = self.phrase_matcher.extract(
            doc, article_id=article_id, article_topic=article_topic, sent_index_map=sent_index_map
        )
        candidates.extend(phrase_candidates)

        # Step 3: Deduplicate across all sources
        candidates = self._deduplicate_all(candidates)

        # Step 4: Score all candidates
        candidates = compute_scores(candidates, known_words=known_words)

        # Step 5: Select top-K with diversity
        return select_top_candidates(candidates, max_total=max_candidates)

    def _deduplicate_all(self, candidates: list[Candidate]) -> list[Candidate]:
        seen: dict[str, Candidate] = {}
        for c in candidates:
            key = c.normalized_text
            if key not in seen:
                seen[key] = c
            else:
                existing = seen[key]
                # Keep the one with richer type
                type_priority = {
                    "idiom": 6, "academic_phrase": 5, "collocation": 4,
                    "phrasal_verb": 3, "noun_phrase": 2, "single_word": 1,
                }
                if type_priority.get(c.candidate_type, 0) > type_priority.get(existing.candidate_type, 0):
                    c.frequency_in_article = existing.frequency_in_article + 1
                    seen[key] = c
                else:
                    existing.frequency_in_article += 1
                    # Merge reason tags
                    for tag in c.reason_tags:
                        if tag not in existing.reason_tags:
                            existing.reason_tags.append(tag)
        return list(seen.values())
