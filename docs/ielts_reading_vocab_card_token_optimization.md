# IELTS Reading App — Vocabulary Card & Token Optimization Guide

> Mục tiêu: thiết kế lại pipeline tạo vocabulary card cho app tự học IELTS Reading qua bài báo, sao cho **tiết kiệm token**, **không làm card bị phình**, nhưng vẫn **đủ thông tin, đúng ngữ cảnh và hấp dẫn với người học**.

---

## 1. Vấn đề hiện tại

Card hiện tại đã có hướng đúng vì có:

- Từ vựng trong ngữ cảnh bài báo.
- Part of speech.
- Topic tag.
- Meaning.
- Câu gốc trong bài.
- Collocations, paraphrases, example.
- Priority score.
- Action: Save / Known.

Tuy nhiên nếu để AI sinh đầy đủ mọi phần cho mọi từ, hệ thống sẽ gặp 2 vấn đề:

1. **Tốn token**: AI phải tự sinh definition, example, collocation, paraphrase, tone, word family cho từng từ.
2. **Card bị phình**: người học nhìn thấy quá nhiều thông tin ngay từ đầu, làm giảm cảm giác học nhanh.

Vì vậy hướng mới là:

> **Dictionary API lấy dữ liệu nền. AI chỉ làm phần context-aware refinement. UI hiển thị compact trước, mở rộng khi cần.**

---

## 2. Nguyên tắc thiết kế mới

### 2.1. Không dùng AI như một từ điển đầy đủ

AI không nên tự sinh toàn bộ thông tin kiểu:

- dictionary definition
- synonyms
- antonyms
- pronunciation
- word forms
- example sentence
- collocations

Những phần này nên lấy từ dictionary/thesaurus API hoặc cache nội bộ.

AI chỉ nên làm những việc từ điển không làm tốt:

1. Chọn từ nào đáng học trong bài.
2. Chọn nghĩa phù hợp nhất với câu trong bài.
3. Rút gọn nghĩa theo ngữ cảnh.
4. Đánh giá priority theo IELTS usefulness.
5. Chọn 2–3 paraphrases phù hợp nhất cho IELTS Reading.
6. Xác định sắc thái trong câu nếu cần: positive / neutral / negative / slightly negative.

---

## 3. Kiến trúc xử lý đề xuất

```text
Article
  ↓
Clean article text
  ↓
Extract candidate vocabulary
  ↓
Normalize word / lemma
  ↓
Dictionary lookup
  ↓
Datamuse / thesaurus lookup
  ↓
AI context selection
  ↓
Compact vocabulary card
  ↓
Save cache vào database
  ↓
Expanded / Practice / Explain generate on demand
```

### 3.1. Ý tưởng chính

Không gửi nguyên bài báo và yêu cầu AI trả về card đầy đủ cho toàn bộ từ.

Thay vào đó:

- Lần 1: AI chỉ chọn candidate words.
- Hệ thống gọi dictionary API để lấy dữ liệu nền.
- Lần 2: AI nhận dữ liệu đã rút gọn và chỉ chọn thông tin khớp với context.
- UI chỉ render card compact.
- Khi người học bấm `Show more`, `Explain`, hoặc `Practice`, mới gọi thêm AI nếu cần.

---

## 4. Dictionary / word API nên dùng

### 4.1. MVP stack đề xuất

| Nguồn | Vai trò | Giai đoạn |
|---|---|---|
| Free Dictionary API / dictionaryapi.dev | definition, POS, phonetics, example, synonyms, antonyms | MVP |
| Datamuse API | synonyms, related words, collocation-like patterns, autocomplete, word frequency hints | MVP |
| Merriam-Webster Learner's Dictionary API | learner-friendly definitions, examples, collocations, audio | Giai đoạn nâng cấp |
| Oxford Dictionaries API | dữ liệu từ điển chất lượng cao, examples, synonyms, pronunciation | Giai đoạn nâng cấp / thương mại |

### 4.2. Khuyến nghị cho app hiện tại

Nên bắt đầu với:

```text
Free Dictionary API hoặc dictionaryapi.dev
+ Datamuse API
+ AI context selector
+ Supabase cache
```

Lý do:

- Dễ tích hợp.
- Phù hợp MVP.
- Không cần để AI sinh mọi thứ.
- Có thể cache dữ liệu để giảm request và token.
- Sau này đổi sang Merriam-Webster/Oxford cũng không ảnh hưởng UI nếu schema nội bộ được thiết kế tốt.

### 4.3. Lưu ý license / quota

Không hard-code giả định rằng API luôn miễn phí hoặc luôn cùng quota. Khi triển khai thật, cần kiểm tra lại:

- Terms of service.
- Rate limit.
- Commercial usage.
- Attribution requirement.
- Có cần API key không.
- Có cho phép cache dữ liệu không.

---

## 5. Cấu trúc card mới

### 5.1. Card không nên là dictionary card

Card tốt cho IELTS Reading không phải là card chứa thật nhiều dữ liệu từ điển.

Card nên trả lời nhanh 4 câu hỏi:

1. Từ này nghĩa là gì trong bài?
2. Nó xuất hiện trong câu nào?
3. Nó có thể bị paraphrase thành gì trong IELTS?
4. Có đáng lưu không?

---

## 6. Compact card — luôn hiển thị

Đây là phiên bản nên render mặc định.

```text
vigilance
noun · Health · Priority 9

Meaning:
careful attention to possible risks; here, excessive alertness.

Context:
“...her level of vigilance is harming our wellbeing.”

IELTS paraphrases:
watchfulness · alertness · careful monitoring
```

### 6.1. Field nên có trong compact card

| Field | Bắt buộc | Giới hạn đề xuất | Ghi chú |
|---|---:|---:|---|
| word | Có | 1 từ/cụm | Headword hoặc cụm đáng học |
| pos | Có | 1 tag | noun, verb, adjective, adverb |
| topic | Có | 1–2 tag | Health, Environment, Education... |
| priority | Có | 1–10 | AI đánh giá độ đáng học |
| meaning_in_context | Có | tối đa 18–22 words | Phần quan trọng nhất |
| context_sentence | Có | 1 câu ngắn, có thể trim | Câu gốc trong bài |
| paraphrases | Có | tối đa 3 items | Ưu tiên IELTS paraphrase |
| collocations | Không bắt buộc trong compact | tối đa 2 items nếu có | Chỉ hiện nếu rất đáng học |

### 6.2. Không nên hiển thị mặc định

Các phần sau không nên render sẵn trong compact card:

- example sentence
- word family
- long explanation
- quiz
- detailed collocations
- all synonyms
- all dictionary definitions
- antonyms
- pronunciation nếu không phải focus hiện tại

---

## 7. Expanded card — chỉ hiện khi người học mở rộng

Khi người học bấm `Show more`, card có thể mở thêm:

```text
Collocations:
level of vigilance · excessive vigilance · constant vigilance

Tone:
slightly negative here

Word family:
vigilant adj. · vigilantly adv. · vigilance n.

Example:
Excessive vigilance about health risks can increase stress.
```

### 7.1. Field nên để expanded

| Field | Nguồn dữ liệu | Ghi chú |
|---|---|---|
| collocations | Dictionary API / Datamuse / AI chọn lọc | Không quá 3 cụm |
| tone | AI | Chỉ cần 1 label ngắn |
| word_family | Dictionary API / morphology lib / AI fallback | Không bắt buộc từ nào cũng có |
| example | Dictionary API trước, AI fallback sau | Ưu tiên ví dụ gần topic bài báo |
| antonyms | Dictionary API / Datamuse | Chỉ hiện khi hữu ích |

---

## 8. Generate on demand

Không nên sinh mọi thứ ngay từ đầu. Các chức năng sau nên gọi khi user chủ động bấm:

### 8.1. Explain

Dùng khi người học muốn hiểu sâu hơn.

Input cho AI:

```json
{
  "word": "vigilance",
  "sentence": "Her level of vigilance is harming our wellbeing.",
  "meaning_in_context": "careful attention to possible risks; here, excessive alertness",
  "dictionary_definition": "the action or state of keeping careful watch for possible danger"
}
```

Output mong muốn:

```json
{
  "explanation": "In this sentence, vigilance means being very watchful about possible health risks. The tone is slightly negative because this watchfulness is harming wellbeing."
}
```

### 8.2. Practice

Chỉ sinh quiz khi user bấm `Practice` hoặc khi từ đã được Save.

Ví dụ output:

```json
{
  "question": "In the article, what does 'vigilance' most likely mean?",
  "options": [
    "careful monitoring",
    "complete relaxation",
    "sudden illness",
    "strong disagreement"
  ],
  "answer": "careful monitoring",
  "explanation": "The sentence mentions a level of vigilance that is harming wellbeing, so it refers to excessive watchfulness."
}
```

### 8.3. More examples

Chỉ sinh thêm example khi người học bấm `More examples`.

---

## 9. JSON schema cho compact card

AI nên trả JSON ngắn, không trả prose dài.

```json
{
  "word": "vigilance",
  "lemma": "vigilance",
  "pos": "noun",
  "topic": "health",
  "priority": 9,
  "meaning_in_context": "careful attention to possible risks; here, excessive alertness",
  "context_sentence": "her level of vigilance is harming our wellbeing",
  "paraphrases": ["watchfulness", "alertness", "careful monitoring"],
  "collocations": ["level of vigilance", "excessive vigilance"],
  "tone": "slightly negative"
}
```

### 9.1. Hard constraints cho AI output

Trong prompt cần ghi rõ:

```text
Return compact JSON only.
No markdown.
No explanation outside JSON.
meaning_in_context: max 22 words.
paraphrases: max 3 items.
collocations: max 2 items.
context_sentence: max 25 words, preserve original wording where possible.
tone: one of positive, neutral, negative, slightly negative, slightly positive.
priority: integer from 1 to 10.
Only include words useful for IELTS Reading.
```

---

## 10. Prompt strategy tiết kiệm token

### 10.1. Step 1 — Extract candidate words

Input:

```json
{
  "article_title": "...",
  "article_text": "...",
  "user_level": "IELTS 6.5-7.5",
  "target": "IELTS Reading vocabulary"
}
```

Prompt:

```text
Extract only vocabulary worth learning for IELTS Reading.
Prioritize academic, semi-academic, topic-specific, and paraphrasable words.
Avoid simple words, proper nouns, rare useless words, and words clear from Vietnamese cognates.
Return JSON only.
Max 12 items.
```

Output:

```json
[
  {
    "word": "vigilance",
    "sentence": "I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.",
    "priority": 9,
    "reason_code": "contextual_academic"
  }
]
```

### 10.2. Step 2 — Dictionary enrichment

Backend gọi dictionary API cho từng từ và lưu cache.

Không cần AI ở bước này.

### 10.3. Step 3 — AI context selection

Chỉ gửi cho AI dữ liệu đã rút gọn:

```json
{
  "word": "vigilance",
  "sentence": "I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.",
  "dictionary_definitions": [
    "the action or state of keeping careful watch for possible danger",
    "watchfulness or alertness"
  ],
  "dictionary_examples": [],
  "candidate_synonyms": ["watchfulness", "alertness", "careful attention", "monitoring"],
  "candidate_collocations": ["level of vigilance", "constant vigilance", "excessive vigilance"]
}
```

Output:

```json
{
  "meaning_in_context": "careful attention to possible risks; here, excessive alertness",
  "paraphrases": ["watchfulness", "alertness", "careful monitoring"],
  "collocations": ["level of vigilance", "excessive vigilance"],
  "tone": "slightly negative",
  "priority": 9
}
```

---

## 11. Database schema đề xuất trên Supabase

### 11.1. Bảng `articles`

```sql
create table articles (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  source_url text,
  source_name text,
  raw_text text,
  cleaned_text text,
  topic text,
  difficulty_level text,
  created_at timestamptz default now()
);
```

### 11.2. Bảng `dictionary_entries`

Dùng để cache dữ liệu từ dictionary API.

```sql
create table dictionary_entries (
  id uuid primary key default gen_random_uuid(),
  lemma text not null,
  language text default 'en',
  source text not null,
  pos text,
  definitions jsonb default '[]'::jsonb,
  synonyms jsonb default '[]'::jsonb,
  antonyms jsonb default '[]'::jsonb,
  examples jsonb default '[]'::jsonb,
  phonetics jsonb default '[]'::jsonb,
  forms jsonb default '[]'::jsonb,
  raw_response jsonb,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  unique (lemma, language, source)
);
```

### 11.3. Bảng `article_vocab_cards`

Dữ liệu gắn với context của từng bài báo.

```sql
create table article_vocab_cards (
  id uuid primary key default gen_random_uuid(),
  article_id uuid references articles(id) on delete cascade,
  word text not null,
  lemma text,
  pos text,
  topic text,
  priority int check (priority between 1 and 10),
  context_sentence text,
  meaning_in_context text,
  paraphrases jsonb default '[]'::jsonb,
  collocations jsonb default '[]'::jsonb,
  tone text,
  status text default 'new', -- new / saved / known / ignored
  ai_model text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);
```

### 11.4. Bảng `vocab_interactions`

Theo dõi hành vi học của user.

```sql
create table vocab_interactions (
  id uuid primary key default gen_random_uuid(),
  card_id uuid references article_vocab_cards(id) on delete cascade,
  action text not null, -- save / known / ignore / practice / explain
  created_at timestamptz default now()
);
```

---

## 12. UI/UX thay đổi cần làm

### 12.1. Compact card mặc định

Card nên ưu tiên scan nhanh:

```text
word + POS + topic + priority
meaning in context
sentence from article
IELTS paraphrases
primary actions
```

### 12.2. Action buttons

Nên làm rõ vai trò từng nút:

| Button | Ý nghĩa |
|---|---|
| Save | Lưu vào danh sách cần học |
| Known | Đã biết, giảm ưu tiên hoặc ẩn khỏi review |
| Ignore | Không muốn học từ này |
| Show more | Mở expanded card |
| Practice | Sinh quiz / bài tập nhỏ |
| Explain | Giải thích sâu hơn theo context |

### 12.3. Priority display

Priority nên vẫn hiển thị, nhưng không cần quá nổi bật hơn nội dung.

Gợi ý:

- `Priority 8–10`: nên học.
- `Priority 5–7`: học nếu liên quan topic.
- `Priority 1–4`: có thể bỏ qua.

### 12.4. Trạng thái card

Nên có trạng thái rõ:

```text
new → saved → practicing → mastered
new → known
new → ignored
```

---

## 13. Token optimization checklist

### 13.1. Backend

- [ ] Cache dictionary response theo `lemma + source`.
- [ ] Cache AI card output theo `article_id + word + sentence_hash`.
- [ ] Không gọi AI lại nếu card đã có.
- [ ] Chỉ enrich từ có priority >= 6 hoặc user chọn học.
- [ ] Chỉ gửi definition/synonym đã rút gọn vào AI, không gửi raw dictionary response quá dài.
- [ ] Trim article text trước khi gửi AI.
- [ ] Với bài dài, chia theo paragraph/chunk.
- [ ] Deduplicate candidate words theo lemma.
- [ ] Không sinh quiz/example/explanation trước.

### 13.2. Prompt

- [ ] Bắt AI trả JSON only.
- [ ] Giới hạn số từ/cụm trả về.
- [ ] Giới hạn meaning tối đa 22 words.
- [ ] Giới hạn paraphrases tối đa 3.
- [ ] Giới hạn collocations tối đa 2.
- [ ] Không yêu cầu AI sinh long explanation trong compact mode.
- [ ] Không yêu cầu AI sinh example cho mọi từ.

### 13.3. UI

- [ ] Compact card là mặc định.
- [ ] Expanded card chỉ mở khi user bấm.
- [ ] Practice sinh on demand.
- [ ] Explain sinh on demand.
- [ ] Không hiển thị toàn bộ dictionary data.
- [ ] Có skeleton/loading cho phần generate on demand.

---

## 14. Card example sau khi sửa

### 14.1. Compact view

```text
vigilance
noun · Health · Priority 9

Meaning:
careful attention to possible risks; here, excessive alertness.

Context:
“I support her decision to live with fewer toxins, but her level of vigilance is harming our wellbeing.”

IELTS paraphrases:
watchfulness · alertness · careful monitoring

[Save] [Known] [Show more] [Practice]
```

### 14.2. Expanded view

```text
Collocations:
level of vigilance · excessive vigilance · constant vigilance

Tone:
slightly negative in this article

Word family:
vigilant adj. · vigilantly adv. · vigilance n.

Example:
Excessive vigilance about health risks can increase stress.
```

---

## 15. MVP implementation plan

### Phase 1 — Refactor card schema

- [ ] Tạo schema `article_vocab_cards`.
- [ ] Chuyển card hiện tại sang compact mode.
- [ ] Chỉ giữ các field: word, pos, topic, priority, meaning_in_context, context_sentence, paraphrases.
- [ ] Đưa collocation/example/word family vào expanded mode.

### Phase 2 — Dictionary cache

- [ ] Tạo bảng `dictionary_entries`.
- [ ] Tích hợp Free Dictionary API hoặc dictionaryapi.dev.
- [ ] Tích hợp Datamuse cho synonyms/related words.
- [ ] Cache response.
- [ ] Deduplicate theo lemma.

### Phase 3 — AI context selector

- [ ] Viết prompt extract candidate words.
- [ ] Viết prompt select meaning in context.
- [ ] Bắt output JSON strict.
- [ ] Thêm validation bằng Pydantic ở FastAPI.
- [ ] Reject hoặc retry khi JSON sai schema.

### Phase 4 — On-demand learning

- [ ] `Show more`: mở expanded card.
- [ ] `Explain`: gọi AI sinh giải thích ngắn.
- [ ] `Practice`: gọi AI sinh quiz.
- [ ] Lưu kết quả quiz/explain nếu cần cache.

### Phase 5 — Review loop

- [ ] Save/Known/Ignore state.
- [ ] Danh sách saved words.
- [ ] Simple review mode.
- [ ] Spaced repetition cơ bản nếu cần.

---

## 16. Definition of Done cho lần cải tiến này

Một card được xem là đạt yêu cầu khi:

- [ ] Người học nhìn card trong 3–5 giây vẫn hiểu được nghĩa chính.
- [ ] Card không dài quá 1 màn hình nhỏ ở compact mode.
- [ ] Có câu gốc trong bài.
- [ ] Meaning bám sát context, không chỉ là dictionary definition.
- [ ] Có tối đa 3 paraphrases hữu ích cho IELTS.
- [ ] Có priority để quyết định học/bỏ qua.
- [ ] Không sinh example/quiz/explain trước khi user cần.
- [ ] Dictionary lookup được cache.
- [ ] AI output được giới hạn token bằng schema và prompt constraints.

---

## 17. Kết luận thiết kế

Hướng tối ưu cho app là:

```text
Compact first
Context-aware meaning
Dictionary-backed data
AI only where needed
Expand on demand
Practice on demand
Cache aggressively
```

Không nên cố làm một card đầy đủ như từ điển. Card nên là một công cụ học nhanh trong lúc đọc bài báo.

Công thức tốt nhất:

> **Ngắn để học nhanh, đủ ngữ cảnh để hiểu đúng, có mở rộng khi muốn học sâu.**

---

## 18. Tài liệu tham khảo nên kiểm tra khi tích hợp

- Free Dictionary API / dictionaryapi.dev — kiểm tra endpoint, response schema, điều kiện sử dụng.
- FreeDictionaryAPI.com — kiểm tra OpenAPI spec, nguồn dữ liệu Wiktionary, khả năng cache.
- Datamuse API — kiểm tra `/words`, `/sug`, `rel_syn`, `rel_ant`, `rel_jjb`, `rel_bga`, `md` flags, quota.
- Merriam-Webster Dictionary API — kiểm tra API key, free/non-commercial terms, Learner's Dictionary API.
- Oxford Dictionaries API — kiểm tra app key/app id, pricing, Words/Search/Lemmas/Thesaurus/Sentences endpoints.
