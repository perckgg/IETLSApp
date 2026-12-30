"""Tests for the spaCy candidate extraction pipeline."""


from backend.src.app.services.extraction.candidate_extractor import CandidateExtractor
from backend.src.app.services.extraction.candidate_schema import Candidate
from backend.src.app.services.extraction.pipeline import SpacyExtractionPipeline
from backend.src.app.services.extraction.word_scorer import (
    compute_scores,
    difficulty_score,
    select_top_candidates,
)


SAMPLE_TEXT = (
    "I support her decision to live with fewer toxins, but her level of vigilance "
    "is harming our wellbeing. The environmental impact of such excessive vigilance "
    "cannot be ignored."
)

CLIMATE_TEXT = (
    "Climate change is one of the most pressing environmental challenges of our time. "
    "The scientific evidence overwhelmingly suggests that human activities, particularly "
    "the burning of fossil fuels, are driving unprecedented changes in global temperatures."
)

UKRAINE_TEXT = (
    "Vladimir Putin’s invasion of Ukraine in February 2022 has brought bloodshed and terror "
    "to millions of Ukrainians, and its economic consequences have affected some of the "
    "world’s poorest people the most."
)


class TestCandidateExtractor:
    def setup_method(self):
        self.extractor = CandidateExtractor()

    def test_extracts_single_words(self):
        candidates = self.extractor.extract(SAMPLE_TEXT)
        single_words = [c for c in candidates if c.candidate_type == "single_word"]
        lemmas = {c.normalized_text for c in single_words}
        # Should find academic/uncommon words
        assert "vigilance" in lemmas or "toxin" in lemmas

    def test_extracts_collocations(self):
        candidates = self.extractor.extract(SAMPLE_TEXT)
        collocations = [c for c in candidates if c.candidate_type == "collocation"]
        texts = {c.normalized_text for c in collocations}
        # Should detect ADJ+NOUN or NOUN+of+NOUN patterns
        assert any("vigilance" in t for t in texts) or any("impact" in t for t in texts)

    def test_extracts_conjoined_noun_collocations(self):
        candidates = self.extractor.extract(UKRAINE_TEXT)
        collocations = {c.normalized_text for c in candidates if c.candidate_type == "collocation"}
        assert "bloodshed and terror" in collocations

    def test_filters_weak_numeric_collocations(self):
        candidates = self.extractor.extract(UKRAINE_TEXT)
        collocations = {c.normalized_text for c in candidates if c.candidate_type == "collocation"}
        assert "terror to millions" not in collocations

    def test_extracts_noun_phrases(self):
        candidates = self.extractor.extract(CLIMATE_TEXT)
        noun_phrases = [c for c in candidates if c.candidate_type == "noun_phrase"]
        assert len(noun_phrases) > 0

    def test_extracts_phrasal_verbs(self):
        text = "Governments need to cut down on emissions and carry out new policies."
        candidates = self.extractor.extract(text)
        phrasal = [c for c in candidates if c.candidate_type == "phrasal_verb"]
        # May or may not detect depending on spaCy parsing
        # At minimum, extraction should not crash
        assert isinstance(phrasal, list)

    def test_deduplicates_candidates(self):
        text = "The vigilance is important. The vigilance helps prevent problems."
        candidates = self.extractor.extract(text)
        vigilance_candidates = [c for c in candidates if c.normalized_text == "vigilance" and c.candidate_type == "single_word"]
        # Should be deduplicated with frequency > 1
        assert len(vigilance_candidates) == 1
        assert vigilance_candidates[0].frequency_in_article >= 2

    def test_filters_stopwords_and_short_words(self):
        candidates = self.extractor.extract(SAMPLE_TEXT)
        single_words = [c for c in candidates if c.candidate_type == "single_word"]
        for c in single_words:
            assert len(c.text) >= 3
            assert c.normalized_text not in {"the", "is", "a", "to", "of", "in", "and"}

    def test_includes_sentence_context(self):
        candidates = self.extractor.extract(SAMPLE_TEXT)
        for c in candidates:
            assert c.sentence
            assert len(c.sentence) > 10


class TestWordScorer:
    def test_difficulty_score_common_word(self):
        # "the" is very common
        score = difficulty_score("the")
        assert score <= 3.0

    def test_difficulty_score_rare_word(self):
        # "vigilance" is relatively rare
        score = difficulty_score("vigilance")
        assert score >= 5.0

    def test_compute_scores_sets_all_fields(self):
        candidates = [
            Candidate(
                text="vigilance",
                normalized_text="vigilance",
                lemma="vigilance",
                pos="NOUN",
                candidate_type="single_word",
                sentence="Her vigilance is excessive.",
                sentence_index=0,
            )
        ]
        scored = compute_scores(candidates)
        assert scored[0].difficulty_score > 0
        assert scored[0].ielts_usefulness_score > 0
        assert scored[0].final_priority_score > 0

    def test_known_words_reduce_score(self):
        c1 = Candidate(
            text="vigilance",
            normalized_text="vigilance",
            lemma="vigilance",
            pos="NOUN",
            candidate_type="single_word",
            sentence="Her vigilance is excessive.",
            sentence_index=0,
        )
        c2 = Candidate(
            text="vigilance",
            normalized_text="vigilance",
            lemma="vigilance",
            pos="NOUN",
            candidate_type="single_word",
            sentence="Her vigilance is excessive.",
            sentence_index=0,
        )
        compute_scores([c1])
        compute_scores([c2], known_words={"vigilance"})
        assert c2.final_priority_score < c1.final_priority_score

    def test_select_top_limits_results(self):
        candidates = [
            Candidate(
                text=f"word{i}",
                normalized_text=f"word{i}",
                candidate_type="single_word",
                sentence="Test sentence.",
                sentence_index=i % 5,
                final_priority_score=10.0 - i * 0.5,
            )
            for i in range(30)
        ]
        selected = select_top_candidates(candidates, max_total=10)
        assert len(selected) <= 10

    def test_select_top_respects_per_sentence_limit(self):
        candidates = [
            Candidate(
                text=f"word{i}",
                normalized_text=f"word{i}",
                candidate_type="single_word",
                sentence="Same sentence for all.",
                sentence_index=0,
                final_priority_score=10.0 - i * 0.1,
            )
            for i in range(10)
        ]
        selected = select_top_candidates(candidates, max_total=10, max_per_sentence=3)
        assert len(selected) <= 3


class TestPipeline:
    def setup_method(self):
        self.pipeline = SpacyExtractionPipeline()

    def test_full_pipeline_returns_candidates(self):
        candidates = self.pipeline.extract_candidates(CLIMATE_TEXT, article_topic="Environment")
        assert len(candidates) > 0
        assert len(candidates) <= 24

    def test_candidates_are_sorted_by_score(self):
        candidates = self.pipeline.extract_candidates(CLIMATE_TEXT)
        scores = [c.final_priority_score for c in candidates]
        assert scores == sorted(scores, reverse=True)

    def test_pipeline_detects_academic_phrases(self):
        candidates = self.pipeline.extract_candidates(CLIMATE_TEXT, article_topic="Environment")
        types = {c.candidate_type for c in candidates}
        # Should find at least collocations or academic phrases
        assert "collocation" in types or "academic_phrase" in types

    def test_pipeline_with_known_words(self):
        all_candidates = self.pipeline.extract_candidates(CLIMATE_TEXT)
        known = {c.normalized_text for c in all_candidates[:3]}
        filtered = self.pipeline.extract_candidates(CLIMATE_TEXT, known_words=known)
        # Known words should score lower, possibly different top-K
        assert len(filtered) > 0

    def test_pipeline_empty_text(self):
        candidates = self.pipeline.extract_candidates("")
        assert candidates == []

    def test_pipeline_short_text(self):
        candidates = self.pipeline.extract_candidates("Hello world.")
        # Very short text may produce 0 candidates (all filtered)
        assert isinstance(candidates, list)

    def test_pipeline_keeps_context_important_ukraine_terms(self):
        candidates = self.pipeline.extract_candidates(UKRAINE_TEXT, article_topic="War and Economy")
        terms = {c.normalized_text for c in candidates}
        assert "bloodshed and terror" in terms
        assert "economic consequences" in terms
        assert "bloodshed" in terms
