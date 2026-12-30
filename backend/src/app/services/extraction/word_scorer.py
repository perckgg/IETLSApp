from wordfreq import zipf_frequency

from backend.src.app.services.extraction.candidate_schema import Candidate

CONTRAST_MARKERS = {"but", "however", "although", "whereas", "despite", "nevertheless", "yet"}
CAUSE_EFFECT_MARKERS = {
    "affect",
    "affected",
    "because",
    "cause",
    "consequence",
    "consequences",
    "consequently",
    "effect",
    "impact",
    "lead",
    "result",
    "therefore",
    "thus",
    "hence",
}
ACADEMIC_ABSTRACT_HEADS = {
    "bloodshed",
    "challenge",
    "consequence",
    "crisis",
    "decline",
    "effect",
    "impact",
    "implication",
    "invasion",
    "pressure",
    "shortage",
    "terror",
    "threat",
}

WEIGHTS = {
    "difficulty": 0.30,
    "ielts_usefulness": 0.25,
    "context_importance": 0.20,
    "phrase_quality": 0.15,
    "user_unknown": 0.10,
}


def difficulty_score(text: str) -> float:
    """Score based on word frequency — rarer words score higher."""
    head = text.split()[-1].lower()
    freq = zipf_frequency(head, "en")

    if freq >= 5.0:
        return 2.0
    if freq >= 4.2:
        return 4.0
    if freq >= 3.5:
        return 6.0
    if freq >= 2.5:
        return 8.0
    if freq >= 1.5:
        return 9.0
    # Very rare — might be noise, moderate score
    return 5.0


def ielts_usefulness_score(candidate: Candidate) -> float:
    """Score based on how useful this candidate is for IELTS learners."""
    score = 5.0

    if candidate.candidate_type in {"academic_phrase", "collocation"}:
        score += 2.0
    if candidate.candidate_type in {"idiom", "phrasal_verb"}:
        score += 1.5
    if candidate.pos in {"NOUN", "ADJ", "VERB"}:
        score += 1.0
    if "phrase_list_match" in candidate.reason_tags:
        score += 2.0
    if has_academic_abstract_head(candidate):
        score += 1.25

    return min(score, 10.0)


def context_importance_score(candidate: Candidate) -> float:
    """Score based on the rhetorical importance of the containing sentence."""
    sent_lower = candidate.sentence.lower()
    score = 5.0

    if any(m in sent_lower for m in CONTRAST_MARKERS):
        score += 2.0
    if any(m in sent_lower for m in CAUSE_EFFECT_MARKERS):
        score += 1.5
    if candidate.sentence_index <= 1:
        score += 1.0
    if candidate.frequency_in_article >= 2:
        score += 0.5

    return min(score, 10.0)


def phrase_quality_score(candidate: Candidate) -> float:
    """Multi-word expressions score higher than single words."""
    type_scores = {
        "single_word": 4.0,
        "noun_phrase": 6.0,
        "collocation": 8.0,
        "phrasal_verb": 8.0,
        "idiom": 9.0,
        "academic_phrase": 9.0,
    }
    return type_scores.get(candidate.candidate_type, 5.0)


def has_academic_abstract_head(candidate: Candidate) -> bool:
    head = (candidate.lemma or candidate.normalized_text.split()[-1]).lower()
    tokens = set(candidate.normalized_text.lower().split())
    return head in ACADEMIC_ABSTRACT_HEADS or bool(tokens & ACADEMIC_ABSTRACT_HEADS)


def compute_scores(candidates: list[Candidate], known_words: set[str] | None = None) -> list[Candidate]:
    """Compute all score components and final priority for each candidate."""
    known = known_words or set()

    for c in candidates:
        c.difficulty_score = difficulty_score(c.normalized_text)
        c.ielts_usefulness_score = ielts_usefulness_score(c)
        c.context_importance_score = context_importance_score(c)
        c.phrase_quality_score = phrase_quality_score(c)

        # User unknown score
        if c.normalized_text in known:
            c.user_unknown_score = 0.0
        else:
            c.user_unknown_score = 7.0

        # Weighted final score
        c.final_priority_score = (
            WEIGHTS["difficulty"] * c.difficulty_score
            + WEIGHTS["ielts_usefulness"] * c.ielts_usefulness_score
            + WEIGHTS["context_importance"] * c.context_importance_score
            + WEIGHTS["phrase_quality"] * c.phrase_quality_score
            + WEIGHTS["user_unknown"] * c.user_unknown_score
        )

    return candidates


def select_top_candidates(
    candidates: list[Candidate],
    max_total: int = 24,
    max_per_sentence: int = 5,
    max_per_headword: int = 2,
) -> list[Candidate]:
    """Select top candidates with diversity constraints."""
    scored = sorted(candidates, key=lambda c: c.final_priority_score, reverse=True)

    selected: list[Candidate] = []
    sentence_counts: dict[int, int] = {}
    headword_counts: dict[str, int] = {}

    for c in scored:
        if len(selected) >= max_total:
            break
        if sentence_counts.get(c.sentence_index, 0) >= max_per_sentence:
            continue
        headword = c.lemma or c.normalized_text
        if headword_counts.get(headword, 0) >= max_per_headword:
            continue

        selected.append(c)
        sentence_counts[c.sentence_index] = sentence_counts.get(c.sentence_index, 0) + 1
        headword_counts[headword] = headword_counts.get(headword, 0) + 1

    return selected
