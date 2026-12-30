from pathlib import Path

from spacy.matcher import PhraseMatcher

from backend.src.app.services.extraction.candidate_schema import Candidate

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "phrase_lists"

FILE_TYPE_MAP = {
    "idioms.txt": "idiom",
    "phrasal_verbs.txt": "phrasal_verb",
    "academic_collocations.txt": "academic_phrase",
    "ielts_topic_phrases.txt": "academic_phrase",
}


class PhraseMatcherService:
    def __init__(self, nlp, phrase_dir: Path | None = None):
        self.nlp = nlp
        self.matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        self.phrase_type_map: dict[str, str] = {}
        self._load_phrase_files(phrase_dir or DATA_DIR)

    def _load_phrase_files(self, phrase_dir: Path):
        for filename, candidate_type in FILE_TYPE_MAP.items():
            path = phrase_dir / filename
            if not path.exists():
                continue

            phrases = [
                line.strip()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")
            ]
            if not phrases:
                continue

            patterns = [self.nlp.make_doc(phrase) for phrase in phrases]
            label = filename.replace(".txt", "").upper()
            self.matcher.add(label, patterns)

            for phrase in phrases:
                self.phrase_type_map[phrase.lower()] = candidate_type

    def extract(
        self, doc, article_id: str | None = None, article_topic: str | None = None, sent_index_map: dict | None = None
    ) -> list[Candidate]:
        results = []
        matches = self.matcher(doc)

        for _, start, end in matches:
            span = doc[start:end]
            normalized = " ".join(span.text.lower().split())
            candidate_type = self.phrase_type_map.get(normalized, "academic_phrase")
            sentence_index = sent_index_map.get(span.sent.start, 0) if sent_index_map else 0

            results.append(Candidate(
                article_id=article_id,
                text=span.text,
                normalized_text=normalized,
                lemma=normalized,
                pos="PHRASE",
                candidate_type=candidate_type,
                sentence=span.sent.text.strip(),
                sentence_index=sentence_index,
                start_char=span.start_char,
                end_char=span.end_char,
                article_topic=article_topic,
                reason_tags=["phrase_list_match"],
            ))

        return results
