# Agent Guide — Candidate Word & Phrase Extraction với spaCy cho IELTS Reading App

## 1. Mục tiêu thay đổi

Tài liệu này mô tả các thay đổi cần triển khai cho phần **extract candidate words/phrases** trong app tự học IELTS Reading qua bài báo.

Mục tiêu chính:

- Không dùng LLM để extract toàn bộ từ/cụm từ từ bài báo.
- Dùng **spaCy local NLP** để tách từ, cụm danh từ, collocation, phrasal verb và idiom candidates.
- Dùng **rule-based scoring** để chọn ra các từ/cụm đáng học.
- Chỉ gửi một tập nhỏ `top candidates` sang AI để refine nghĩa theo context.
- Giảm token, giảm chi phí, nhưng vẫn giữ card đủ hấp dẫn và có chiều sâu cho người học IELTS Reading.

---

## 2. Nguyên tắc thiết kế

### 2.1. Không để AI làm việc của NLP pipeline

Không dùng flow này:

```text
Article → LLM → full vocabulary cards
```

Flow này tốn token, khó kiểm soát output, khó scale.

Thay vào đó dùng flow:

```text
Article
  ↓
Clean text
  ↓
spaCy NLP parse
  ↓
Extract word/phrase candidates
  ↓
Normalize + deduplicate
  ↓
Rule-based scoring
  ↓
Dictionary / phrase lookup
  ↓
AI refine top candidates only
  ↓
Render compact vocabulary cards
```

### 2.2. spaCy chỉ extract candidates, không quyết định cuối cùng

spaCy giúp lấy:

- single words
- noun phrases
- collocation candidates
- phrasal verbs
- dependency-based phrases
- idioms từ phrase list

Nhưng spaCy không tự biết cụm nào “đáng học IELTS”. Phần chọn cuối cùng cần scoring.

### 2.3. Card nên ưu tiên context-aware learning

Mỗi card không nên quá dài. Card chính chỉ cần:

```text
word / phrase
POS
topic
priority
meaning in context
original sentence
IELTS paraphrases
useful phrase/collocation
```

Các phần sâu hơn như quiz, explanation, word family, examples nên lazy load hoặc generate on demand.

---

## 3. Dependencies cần thêm

### 3.1. Python packages

```bash
pip install spacy wordfreq
python -m spacy download en_core_web_sm
```

Khuyến nghị cho production hoặc chất lượng tốt hơn:

```bash
python -m spacy download en_core_web_md
```

### 3.2. Optional packages

Có thể bổ sung sau:

```bash
pip install wordninja
pip install wordfreq
```

Ý nghĩa:

| Package | Mục đích |
|---|---|
| `spacy` | POS tagging, lemmatization, dependency parsing, noun chunks |
| `wordfreq` | Ước lượng độ phổ biến/độ khó của từ |
| `wordninja` | Tách từ nếu gặp text dính liền, không bắt buộc |

---

## 4. Cấu trúc thư mục đề xuất

```text
app/
  services/
    article_parser.py
    candidate_extractor.py
    phrase_matcher_service.py
    word_scorer.py
    dictionary_service.py
    ai_refiner.py
    vocab_card_service.py

  data/
    stopwords/
      basic_english_words.txt
      ielts_ignore_words.txt

    phrase_lists/
      idioms.txt
      phrasal_verbs.txt
      academic_collocations.txt
      ielts_topic_phrases.txt

  schemas/
    candidate.py
    vocab_card.py
```

---

## 5. Các loại candidate cần extract

Agent cần extract tối thiểu 5 nhóm sau.

### 5.1. Single words

Lấy các từ đơn có POS thuộc:

```text
NOUN
VERB
ADJ
ADV
```

Mặc định bỏ:

- stopwords
- proper nouns
- numbers
- punctuation
- từ quá ngắn
- từ quá cơ bản
- từ user đã mark Known

Ví dụ:

```text
Sentence:
I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.

Single word candidates:
- support
- decision
- toxins
- level
- vigilance
- harming
- wellbeing
```

Sau filtering:

```text
- toxin
- vigilance
- harm
- wellbeing
```

---

### 5.2. Noun phrases

Dùng `doc.noun_chunks`.

Ví dụ:

```text
- her decision
- fewer toxins
- her level
- our wellbeing
```

Không giữ tất cả noun chunks. Cần scoring và filter.

Nên ưu tiên noun phrases có:

- head noun là academic/topic word
- độ dài 2–5 tokens
- không bắt đầu bằng đại từ quá chung chung nếu phrase không có giá trị
- chứa danh từ trừu tượng hoặc chủ đề IELTS

Ví dụ nên giữ:

```text
public health concerns
environmental impact
long-term exposure
economic inequality
mental wellbeing
```

Ví dụ nên bỏ:

```text
her decision
this thing
many people
our way
```

---

### 5.3. Collocation candidates

Dùng `Matcher` hoặc dependency rules để lấy các pattern:

```text
ADJ + NOUN
VERB + NOUN
ADV + ADJ
NOUN + PREP + NOUN
VERB + PREP
VERB + PARTICLE
```

Ví dụ:

```text
excessive vigilance
constant exposure
public concern
harm wellbeing
reduce exposure
highly effective
level of vigilance
exposure to toxins
```

Các collocation quan trọng cho IELTS Reading vì câu hỏi thường paraphrase từ/cụm, không chỉ hỏi từ đơn.

---

### 5.4. Phrasal verbs

Phrasal verbs có thể extract bằng 2 cách:

1. Rule dependency với spaCy:
   - verb có child `prt`
   - verb có preposition đi kèm

2. Phrase list:
   - dùng danh sách phrasal verbs phổ biến
   - match bằng `PhraseMatcher`

Ví dụ:

```text
cut down on
give up
look after
deal with
rely on
come across
put off
bring about
lead to
result in
```

Lưu ý: không phải mọi `VERB + PREP` đều là phrasal verb. Cần scoring và phrase list để giảm false positive.

---

### 5.5. Idioms / fixed expressions

Không kỳ vọng spaCy tự phát hiện idiom. Cần dùng `PhraseMatcher` với list idioms/fixed expressions.

Ví dụ list:

```text
a double-edged sword
at odds with
in the long run
by and large
take something for granted
on the other hand
as a result
in light of
```

Với IELTS Reading, nên mở rộng sang **academic discourse phrases**:

```text
in contrast
as a consequence
to some extent
in terms of
with regard to
in relation to
```

---

## 6. Schema candidate trung gian

Tạo schema thống nhất để mọi loại candidate đều có thể đi qua cùng scoring pipeline.

```python
from pydantic import BaseModel
from typing import Literal, Optional, List

CandidateType = Literal[
    "single_word",
    "noun_phrase",
    "collocation",
    "phrasal_verb",
    "idiom",
    "academic_phrase"
]

class Candidate(BaseModel):
    text: str
    normalized_text: str
    lemma: Optional[str] = None
    pos: Optional[str] = None
    candidate_type: CandidateType

    sentence: str
    sentence_index: int
    start_char: Optional[int] = None
    end_char: Optional[int] = None

    article_id: Optional[str] = None
    article_topic: Optional[str] = None

    frequency_in_article: int = 1

    difficulty_score: float = 0
    ielts_usefulness_score: float = 0
    context_importance_score: float = 0
    user_unknown_score: float = 0
    phrase_quality_score: float = 0
    final_priority_score: float = 0

    reason_tags: List[str] = []
```

---

## 7. Candidate extraction service

Tạo file:

```text
app/services/candidate_extractor.py
```

### 7.1. Service responsibilities

`CandidateExtractor` cần làm:

- load spaCy model một lần khi app start
- parse article text
- split sentences
- extract single words
- extract noun chunks
- extract matcher-based collocations
- extract dependency-based phrasal verbs
- call phrase matcher service để detect idioms/academic phrases
- normalize candidates
- deduplicate candidates
- return list `Candidate`

### 7.2. Code skeleton

```python
import spacy
from spacy.matcher import Matcher
from typing import List

from app.schemas.candidate import Candidate

class CandidateExtractor:
    def __init__(self, model_name: str = "en_core_web_sm"):
        self.nlp = spacy.load(model_name)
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
        ]
        self.matcher.add("COLLOCATION", patterns)

    def extract(self, article_id: str, text: str, article_topic: str | None = None) -> List[Candidate]:
        doc = self.nlp(text)
        sent_index_map = {sent.start: idx for idx, sent in enumerate(doc.sents)}

        candidates: List[Candidate] = []
        candidates.extend(self._extract_single_words(article_id, doc, article_topic, sent_index_map))
        candidates.extend(self._extract_noun_phrases(article_id, doc, article_topic, sent_index_map))
        candidates.extend(self._extract_collocations(article_id, doc, article_topic, sent_index_map))
        candidates.extend(self._extract_phrasal_verbs(article_id, doc, article_topic, sent_index_map))

        return self._deduplicate(candidates)

    def _sent_index(self, sent, sent_index_map):
        return sent_index_map.get(sent.start, 0)

    def _extract_single_words(self, article_id, doc, article_topic, sent_index_map):
        results = []
        for sent in doc.sents:
            for token in sent:
                if self._is_valid_single_word(token):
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

    def _extract_noun_phrases(self, article_id, doc, article_topic, sent_index_map):
        results = []
        for chunk in doc.noun_chunks:
            text = chunk.text.strip()
            if self._is_valid_phrase(text):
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

    def _extract_collocations(self, article_id, doc, article_topic, sent_index_map):
        results = []
        matches = self.matcher(doc)

        for match_id, start, end in matches:
            span = doc[start:end]
            if self._is_valid_phrase(span.text):
                results.append(Candidate(
                    article_id=article_id,
                    text=span.text,
                    normalized_text=self._normalize_phrase(span.text),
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

    def _extract_phrasal_verbs(self, article_id, doc, article_topic, sent_index_map):
        results = []
        for sent in doc.sents:
            for token in sent:
                if token.pos_ != "VERB":
                    continue

                particles = [
                    child for child in token.children
                    if child.dep_ in {"prt", "prep"}
                ]

                for particle in particles:
                    phrase = f"{token.lemma_.lower()} {particle.text.lower()}"
                    if self._is_valid_phrase(phrase):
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
            and token.pos_ != "PROPN"
        )

    def _is_valid_phrase(self, text: str) -> bool:
        tokens = text.split()
        return (
            2 <= len(tokens) <= 6
            and all(any(ch.isalpha() for ch in token) for token in tokens)
        )

    def _normalize_phrase(self, text: str) -> str:
        return " ".join(text.lower().strip().split())

    def _deduplicate(self, candidates: List[Candidate]) -> List[Candidate]:
        seen = {}
        for c in candidates:
            key = (c.normalized_text, c.candidate_type)
            if key not in seen:
                seen[key] = c
            else:
                seen[key].frequency_in_article += 1
        return list(seen.values())
```

---

## 8. PhraseMatcher service

Tạo file:

```text
app/services/phrase_matcher_service.py
```

### 8.1. Mục tiêu

Dùng `PhraseMatcher` để match các cụm có sẵn:

- idioms
- phrasal verbs phổ biến
- academic phrases
- IELTS topic phrases
- discourse markers

### 8.2. Data files

```text
app/data/phrase_lists/
  idioms.txt
  phrasal_verbs.txt
  academic_collocations.txt
  ielts_topic_phrases.txt
```

Mỗi file một phrase trên một dòng.

Ví dụ `academic_collocations.txt`:

```text
environmental impact
public health
long-term exposure
economic inequality
social mobility
mental wellbeing
scientific evidence
adverse effects
potential benefits
```

Ví dụ `idioms.txt`:

```text
a double-edged sword
in the long run
take for granted
at odds with
by and large
```

### 8.3. Code skeleton

```python
from spacy.matcher import PhraseMatcher
from pathlib import Path

from app.schemas.candidate import Candidate

class PhraseMatcherService:
    def __init__(self, nlp, phrase_dir: str = "app/data/phrase_lists"):
        self.nlp = nlp
        self.matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        self.phrase_type_map = {}
        self._load_phrase_files(Path(phrase_dir))

    def _load_phrase_files(self, phrase_dir: Path):
        file_type_map = {
            "idioms.txt": "idiom",
            "phrasal_verbs.txt": "phrasal_verb",
            "academic_collocations.txt": "academic_phrase",
            "ielts_topic_phrases.txt": "academic_phrase",
        }

        for filename, candidate_type in file_type_map.items():
            path = phrase_dir / filename
            if not path.exists():
                continue

            phrases = [
                line.strip()
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")
            ]

            patterns = [self.nlp.make_doc(phrase) for phrase in phrases]
            label = filename.replace(".txt", "").upper()
            self.matcher.add(label, patterns)

            for phrase in phrases:
                self.phrase_type_map[phrase.lower()] = candidate_type

    def extract(self, article_id: str, doc, article_topic: str | None = None, sent_index_map=None):
        results = []
        matches = self.matcher(doc)

        for match_id, start, end in matches:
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
```

---

## 9. Scoring service

Tạo file:

```text
app/services/word_scorer.py
```

### 9.1. Score components

Final priority nên được tính bằng nhiều thành phần.

```text
final_priority_score =
  0.30 * difficulty_score
+ 0.25 * ielts_usefulness_score
+ 0.20 * context_importance_score
+ 0.15 * phrase_quality_score
+ 0.10 * user_unknown_score
```

Sau đó map sang priority 1–10:

```text
priority = round(final_priority_score)
```

### 9.2. Difficulty score

Dùng `wordfreq.zipf_frequency`.

Ý tưởng:

- Từ quá phổ biến → điểm thấp
- Từ trung bình/khó → điểm cao
- Từ cực hiếm hoặc OCR noise → không nhất thiết cao, cần filter

```python
from wordfreq import zipf_frequency

def difficulty_score(text: str) -> float:
    head = text.split()[-1].lower()
    freq = zipf_frequency(head, "en")

    if freq >= 5.0:
        return 2
    if freq >= 4.2:
        return 4
    if freq >= 3.5:
        return 6
    if freq >= 2.5:
        return 8
    return 5
```

### 9.3. IELTS usefulness score

Tăng điểm nếu candidate thuộc:

- academic phrase
- abstract noun
- formal verb
- adjective/adverb dùng trong academic reading/writing
- health/environment/technology/education/society topic
- cụm có khả năng paraphrase

```python
def ielts_usefulness_score(candidate) -> float:
    score = 5

    if candidate.candidate_type in {"academic_phrase", "collocation"}:
        score += 2

    if candidate.candidate_type in {"idiom", "phrasal_verb"}:
        score += 1.5

    if candidate.pos in {"NOUN", "ADJ", "VERB"}:
        score += 1

    if any(tag in candidate.reason_tags for tag in ["topic_word", "academic_word"]):
        score += 2

    return min(score, 10)
```

### 9.4. Context importance score

Tăng điểm nếu candidate nằm trong câu quan trọng:

- title/subtitle
- topic sentence
- sentence có contrast: `but`, `however`, `although`, `whereas`, `despite`
- sentence có cause/effect: `because`, `therefore`, `lead to`, `result in`
- sentence có claim/opinion
- sentence gần conclusion

```python
CONTRAST_MARKERS = {"but", "however", "although", "whereas", "despite", "nevertheless"}
CAUSE_EFFECT_MARKERS = {"because", "therefore", "thus", "hence", "result", "lead", "cause"}

def context_importance_score(candidate) -> float:
    sent = candidate.sentence.lower()
    score = 5

    if any(m in sent for m in CONTRAST_MARKERS):
        score += 2

    if any(m in sent for m in CAUSE_EFFECT_MARKERS):
        score += 1.5

    if candidate.sentence_index <= 1:
        score += 1

    return min(score, 10)
```

### 9.5. Phrase quality score

Dùng để ưu tiên cụm từ hay hơn từ lẻ.

```python
def phrase_quality_score(candidate) -> float:
    if candidate.candidate_type == "single_word":
        return 4
    if candidate.candidate_type == "noun_phrase":
        return 5
    if candidate.candidate_type == "collocation":
        return 8
    if candidate.candidate_type == "phrasal_verb":
        return 8
    if candidate.candidate_type == "idiom":
        return 9
    if candidate.candidate_type == "academic_phrase":
        return 9
    return 5
```

### 9.6. User unknown score

Nếu user đã biết từ/cụm thì giảm điểm.

Data input từ DB:

```text
known_words
saved_words
ignored_words
weak_words
```

Rule:

```text
Known → 0
Ignored → 0
Previously saved but not mastered → 8
Weak word → 10
New word → 7
```

---

## 10. Filtering rules

Sau khi score, cần filter.

### 10.1. Hard filters

Bỏ candidate nếu:

- text rỗng
- chỉ gồm số/ký tự
- quá ngắn
- quá dài trên 6 tokens
- là proper noun không có giá trị học
- chứa URL/email
- thuộc ignore list
- user đã mark Known
- frequency quá thấp và không có trong dictionary/phrase list

### 10.2. Soft filters

Giữ lại nếu:

- priority >= 7
- hoặc có phrase list match
- hoặc là academic phrase
- hoặc xuất hiện trong câu context quan trọng
- hoặc user từng học sai nhóm từ tương tự

### 10.3. Top-K selection

Không gửi quá nhiều sang AI.

MVP default:

```text
top 10 candidates/article
max 15 candidates/article
max 3 phrases from same sentence
max 2 candidates with same headword
```

---

## 11. Dictionary lookup strategy

Sau khi đã có candidates, gọi dictionary API/cache.

### 11.1. Single word

Lookup theo lemma:

```text
vigilance → dictionary lookup
toxins → toxin
harming → harm
```

### 11.2. Phrase

Với phrase, thử theo thứ tự:

```text
1. phrase exact match trong local phrase list/cache
2. dictionary API exact phrase nếu hỗ trợ
3. lookup headword/root word
4. AI refine nếu phrase priority cao
```

Ví dụ:

```text
level of vigilance
```

Dictionary có thể không có phrase này. Khi đó lookup:

```text
vigilance
```

Rồi dùng phrase làm `useful_phrase` trong card.

---

## 12. AI refine input/output

### 12.1. Không gửi full article

Chỉ gửi:

- candidate text
- type
- sentence
- article topic
- dictionary definitions
- synonyms
- collocations nếu có
- reason tags

### 12.2. AI input example

```json
{
  "candidate": {
    "text": "level of vigilance",
    "headword": "vigilance",
    "candidate_type": "collocation",
    "sentence": "I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.",
    "article_topic": "health and wellness",
    "priority": 9,
    "reason_tags": ["collocation", "contrast_sentence", "academic_word"]
  },
  "dictionary": {
    "headword": "vigilance",
    "pos": "noun",
    "definitions": [
      "the action or state of keeping careful watch for possible danger"
    ],
    "synonyms": ["watchfulness", "alertness"]
  }
}
```

### 12.3. AI output example

```json
{
  "headword": "vigilance",
  "display_text": "vigilance",
  "useful_phrase": "level of vigilance",
  "pos": "noun",
  "meaning_in_context": "careful attention to risks; here, excessive alertness",
  "paraphrases": ["watchfulness", "alertness", "careful monitoring"],
  "tone": "slightly_negative",
  "priority": 9
}
```

### 12.4. Output constraints

Prompt phải bắt AI trả JSON ngắn:

```text
Return compact JSON only.
meaning_in_context: max 18 words.
paraphrases: max 3 items.
useful_phrase: max 1 item.
tone: one of positive, neutral, negative, slightly_positive, slightly_negative.
Do not generate long explanations.
Do not create quiz unless requested.
```

---

## 13. Card rendering rule

### 13.1. Compact card

Card mặc định:

```text
vigilance
noun · Health · Priority 9

Meaning:
careful attention to risks; here, excessive alertness

Useful phrase:
level of vigilance

Context:
“...her level of vigilance is harming our wellbeing.”

Paraphrases:
watchfulness · alertness · careful monitoring
```

### 13.2. Expanded card

Chỉ hiện khi user bấm expand:

```text
Tone:
slightly negative in this article

Pattern:
level of + noun

Example:
Excessive vigilance about health risks can increase stress.
```

### 13.3. Generate on demand

Không generate sẵn:

- quiz
- detailed explanation
- multiple examples
- word family
- grammar explanation

Chỉ generate khi user bấm:

```text
Explain
Practice
More examples
Word family
```

---

## 14. Data model đề xuất

### 14.1. `candidate_terms`

Lưu candidates đã extract trước khi AI refine.

```sql
create table candidate_terms (
  id uuid primary key default gen_random_uuid(),
  article_id uuid not null,
  text text not null,
  normalized_text text not null,
  lemma text,
  pos text,
  candidate_type text not null,

  sentence text not null,
  sentence_index int,
  start_char int,
  end_char int,

  frequency_in_article int default 1,

  difficulty_score numeric default 0,
  ielts_usefulness_score numeric default 0,
  context_importance_score numeric default 0,
  user_unknown_score numeric default 0,
  phrase_quality_score numeric default 0,
  final_priority_score numeric default 0,

  reason_tags jsonb default '[]'::jsonb,

  created_at timestamptz default now()
);
```

### 14.2. `dictionary_entries`

Cache dictionary data.

```sql
create table dictionary_entries (
  id uuid primary key default gen_random_uuid(),
  headword text not null,
  pos text,
  definitions jsonb default '[]'::jsonb,
  synonyms jsonb default '[]'::jsonb,
  antonyms jsonb default '[]'::jsonb,
  examples jsonb default '[]'::jsonb,
  source text,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),

  unique(headword, pos, source)
);
```

### 14.3. `vocab_cards`

Card cuối cùng sau khi AI refine.

```sql
create table vocab_cards (
  id uuid primary key default gen_random_uuid(),
  article_id uuid not null,

  headword text not null,
  display_text text not null,
  useful_phrase text,
  pos text,
  topic text,

  meaning_in_context text not null,
  context_sentence text not null,
  paraphrases jsonb default '[]'::jsonb,
  tone text,
  priority int not null,

  source_candidate_id uuid,
  status text default 'new',

  created_at timestamptz default now(),
  updated_at timestamptz default now()
);
```

---

## 15. Example end-to-end

### 15.1. Input sentence

```text
I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.
```

### 15.2. Extracted candidates

```json
[
  {
    "text": "vigilance",
    "candidate_type": "single_word",
    "priority": 9
  },
  {
    "text": "level of vigilance",
    "candidate_type": "collocation",
    "priority": 9
  },
  {
    "text": "toxins",
    "candidate_type": "single_word",
    "priority": 7
  },
  {
    "text": "wellbeing",
    "candidate_type": "single_word",
    "priority": 6
  },
  {
    "text": "harm wellbeing",
    "candidate_type": "collocation",
    "priority": 6
  }
]
```

### 15.3. Top candidates sent to AI

```json
[
  {
    "text": "level of vigilance",
    "headword": "vigilance",
    "candidate_type": "collocation",
    "sentence": "I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.",
    "dictionary_definitions": [
      "the action or state of keeping careful watch for possible danger"
    ],
    "synonyms": ["watchfulness", "alertness"]
  },
  {
    "text": "toxins",
    "headword": "toxin",
    "candidate_type": "single_word",
    "sentence": "I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing."
  }
]
```

### 15.4. Final card

```json
{
  "headword": "vigilance",
  "display_text": "vigilance",
  "useful_phrase": "level of vigilance",
  "pos": "noun",
  "topic": "health",
  "meaning_in_context": "careful attention to risks; here, excessive alertness",
  "context_sentence": "her level of vigilance is harming our wellbeing",
  "paraphrases": ["watchfulness", "alertness", "careful monitoring"],
  "tone": "slightly_negative",
  "priority": 9
}
```

---

## 16. Implementation checklist cho agent

### Phase 1 — Basic spaCy extractor

- [ ] Add `spacy` dependency.
- [ ] Download `en_core_web_sm`.
- [ ] Create `Candidate` schema.
- [ ] Create `CandidateExtractor`.
- [ ] Extract single words.
- [ ] Extract noun chunks.
- [ ] Add basic hard filters.
- [ ] Return candidates with sentence context.

### Phase 2 — Phrase extraction

- [ ] Add `Matcher` rules for collocations.
- [ ] Add `NOUN + of + NOUN`.
- [ ] Add `NOUN + to + NOUN`.
- [ ] Add `ADJ + NOUN`.
- [ ] Add `VERB + NOUN`.
- [ ] Add `ADV + ADJ`.
- [ ] Add dependency rule for phrasal verbs.
- [ ] Add `PhraseMatcherService`.
- [ ] Create phrase list files.

### Phase 3 — Scoring

- [ ] Add `wordfreq`.
- [ ] Implement difficulty score.
- [ ] Implement IELTS usefulness score.
- [ ] Implement context importance score.
- [ ] Implement phrase quality score.
- [ ] Implement user unknown score.
- [ ] Compute final priority.
- [ ] Select top 10–15 candidates per article.

### Phase 4 — Dictionary and AI refinement

- [ ] Lookup dictionary by lemma/headword.
- [ ] Cache dictionary entries.
- [ ] Send only top candidates to AI.
- [ ] Force AI compact JSON response.
- [ ] Store final cards.
- [ ] Render compact card by default.
- [ ] Lazy load expanded content.

### Phase 5 — Evaluation

- [ ] Test with at least 20 articles.
- [ ] Measure average candidates extracted/article.
- [ ] Measure candidates sent to AI/article.
- [ ] Measure token usage before/after.
- [ ] Manually review precision of top 10 candidates.
- [ ] Adjust scoring weights.

---

## 17. Acceptance criteria

Agent implementation is acceptable when:

- Extractor runs without LLM.
- Each article returns both words and phrases.
- The system can detect at least:
  - single words
  - noun phrases
  - collocations
  - phrasal verbs
  - idiom/academic phrase list matches
- Top candidates are usually useful for IELTS Reading.
- No more than 10–15 candidates are sent to AI per article by default.
- AI output is compact JSON.
- Vocabulary cards remain compact but include at least:
  - headword
  - useful phrase if available
  - POS
  - meaning in context
  - context sentence
  - paraphrases
  - priority

---

## 18. Notes for future improvement

Sau MVP, có thể cải thiện bằng:

- user-specific adaptive scoring
- tracking known/weak/saved words
- better phrase list from real IELTS materials
- using `en_core_web_md` for better vectors
- adding semantic similarity to group duplicates
- adding collocation frequency from corpus
- adding CEFR level estimation
- adding spaced repetition based on user performance

Không cần triển khai tất cả ngay trong MVP.
