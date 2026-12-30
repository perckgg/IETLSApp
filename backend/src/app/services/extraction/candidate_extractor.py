import spacy
from spacy.matcher import Matcher

from backend.src.app.services.extraction.candidate_schema import Candidate

_nlp = None


def get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


class CandidateExtractor:
    def __init__(self, nlp=None):
        self.nlp = nlp or get_nlp()
        self.matcher = Matcher(self.nlp.vocab)
        self._setup_matchers()

    def _setup_matchers(self):
        patterns = [
            # ADJ + NOUN: excessive vigilance
            [{"POS": "ADJ"}, {"POS": "NOUN"}],
            # ADV + ADJ: highly effective
            [{"POS": "ADV"}, {"POS": "ADJ"}],
            # NOUN + of + NOUN: level of vigilance
            [{"POS": "NOUN"}, {"LOWER": "of"}, {"POS": "NOUN"}],
            # NOUN + to + NOUN: exposure to toxins
            [{"POS": "NOUN"}, {"LOWER": "to"}, {"POS": "NOUN"}],
            # VERB + NOUN: harm wellbeing
            [{"POS": "VERB"}, {"POS": "NOUN"}],
            # NOUN + and + NOUN: bloodshed and terror
            [{"POS": "NOUN"}, {"LOWER": {"IN": ["and", "or"]}}, {"POS": "NOUN"}],
        ]
        self.matcher.add("COLLOCATION", patterns)

    def extract(
        self, text: str, article_id: str | None = None, article_topic: str | None = None
    ) -> list[Candidate]:
        doc = self.nlp(text)
        return self.extract_from_doc(doc, article_id=article_id, article_topic=article_topic)

    def extract_from_doc(
        self, doc, article_id: str | None = None, article_topic: str | None = None
    ) -> list[Candidate]:
        sent_index_map = {sent.start: idx for idx, sent in enumerate(doc.sents)}

        candidates: list[Candidate] = []
        candidates.extend(self._extract_single_words(doc, article_id, article_topic, sent_index_map))
        candidates.extend(self._extract_noun_phrases(doc, article_id, article_topic, sent_index_map))
        candidates.extend(self._extract_collocations(doc, article_id, article_topic, sent_index_map))
        candidates.extend(self._extract_phrasal_verbs(doc, article_id, article_topic, sent_index_map))

        return self._deduplicate(candidates)

    def _sent_index(self, sent, sent_index_map: dict) -> int:
        return sent_index_map.get(sent.start, 0)

    def _extract_single_words(self, doc, article_id, article_topic, sent_index_map) -> list[Candidate]:
        results = []
        for sent in doc.sents:
            for token in sent:
                if not self._is_valid_single_word(token):
                    continue
                results.append(Candidate(
                    article_id=article_id,
                    text=token.text,
                    normalized_text=token.lemma_.lower(),
                    lemma=token.lemma_.lower(),
                    pos=token.pos_,
                    candidate_type="single_word",
                    sentence=sent.text.strip(),
                    sentence_index=self._sent_index(sent, sent_index_map),
                    start_char=token.idx,
                    end_char=token.idx + len(token.text),
                    article_topic=article_topic,
                ))
        return results

    def _extract_noun_phrases(self, doc, article_id, article_topic, sent_index_map) -> list[Candidate]:
        results = []
        for chunk in doc.noun_chunks:
            chunk = self._trim_noun_chunk(chunk)
            text = chunk.text.strip()
            if not self._is_valid_phrase(text):
                continue
            # Skip phrases starting with pronouns/determiners only
            first_pos = doc[chunk.start].pos_
            if first_pos in {"PRON", "DET"} and len(chunk) <= 2:
                continue
            results.append(Candidate(
                article_id=article_id,
                text=text,
                normalized_text=self._normalize_phrase(text),
                lemma=chunk.root.lemma_.lower(),
                pos="NOUN_PHRASE",
                candidate_type="noun_phrase",
                sentence=chunk.sent.text.strip(),
                sentence_index=self._sent_index(chunk.sent, sent_index_map),
                start_char=chunk.start_char,
                end_char=chunk.end_char,
                article_topic=article_topic,
            ))
        return results

    def _extract_collocations(self, doc, article_id, article_topic, sent_index_map) -> list[Candidate]:
        results = []
        matches = self.matcher(doc)
        for _, start, end in matches:
            span = doc[start:end]
            text = span.text.strip()
            if not self._is_valid_phrase(text) or not self._is_valid_collocation_span(span):
                continue
            results.append(Candidate(
                article_id=article_id,
                text=text,
                normalized_text=self._normalize_phrase(text),
                lemma=span.root.lemma_.lower(),
                pos="COLLOCATION",
                candidate_type="collocation",
                sentence=span.sent.text.strip(),
                sentence_index=self._sent_index(span.sent, sent_index_map),
                start_char=span.start_char,
                end_char=span.end_char,
                article_topic=article_topic,
            ))
        return results

    def _extract_phrasal_verbs(self, doc, article_id, article_topic, sent_index_map) -> list[Candidate]:
        results = []
        for sent in doc.sents:
            for token in sent:
                if token.pos_ != "VERB":
                    continue
                particles = [
                    child for child in token.children
                    if child.dep_ in {"prt", "prep"} and child.pos_ in {"ADP", "PART"}
                ]
                for particle in particles:
                    phrase = f"{token.lemma_.lower()} {particle.text.lower()}"
                    results.append(Candidate(
                        article_id=article_id,
                        text=phrase,
                        normalized_text=phrase,
                        lemma=token.lemma_.lower(),
                        pos="PHRASAL_VERB",
                        candidate_type="phrasal_verb",
                        sentence=sent.text.strip(),
                        sentence_index=self._sent_index(sent, sent_index_map),
                        start_char=token.idx,
                        end_char=particle.idx + len(particle.text),
                        article_topic=article_topic,
                    ))
        return results

    def _is_valid_single_word(self, token) -> bool:
        return (
            token.pos_ in {"NOUN", "VERB", "ADJ", "ADV"}
            and token.is_alpha
            and not token.is_stop
            and not token.like_num
            and len(token.text) >= 3
            and token.ent_type_ not in {"PERSON", "GPE", "ORG", "DATE", "MONEY"}
        )

    def _is_valid_phrase(self, text: str) -> bool:
        tokens = text.split()
        return 2 <= len(tokens) <= 6 and all(any(ch.isalpha() for ch in t) for t in tokens)

    def _is_valid_collocation_span(self, span) -> bool:
        if any(token.ent_type_ in {"CARDINAL", "DATE", "MONEY", "PERCENT"} for token in span):
            return False
        weak_heads = {"people", "person", "thing", "things", "someone", "something", "million", "millions"}
        return span[-1].lemma_.lower() not in weak_heads

    def _trim_noun_chunk(self, chunk):
        start = chunk.start
        while start < chunk.end - 1 and chunk.doc[start].pos_ in {"DET", "PRON"}:
            start += 1
        return chunk.doc[start : chunk.end]

    def _normalize_phrase(self, text: str) -> str:
        return " ".join(text.lower().strip().split())

    def _deduplicate(self, candidates: list[Candidate]) -> list[Candidate]:
        seen: dict[tuple, Candidate] = {}
        for c in candidates:
            key = (c.normalized_text, c.candidate_type)
            if key not in seen:
                seen[key] = c
            else:
                seen[key].frequency_in_article += 1
        return list(seen.values())
