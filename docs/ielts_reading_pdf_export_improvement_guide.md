# IELTS Reading App — PDF Export & Vocabulary Card Improvement Guide

## 1. Mục tiêu thay đổi

Tài liệu này tổng hợp các thay đổi cần thiết cho phần **PDF export** của app tự học IELTS Reading.

Mục tiêu chính:

- Giữ PDF dễ đọc, rõ ràng, có cảm giác như một study handout.
- Giữ card vocabulary gọn để không phình UI/PDF.
- Tiết kiệm token AI bằng cách chỉ yêu cầu AI sinh phần thật sự cần.
- Cải thiện chất lượng context, highlight, phrase/collocation và practice.
- **Không giảm hoặc thay đổi số lượng core vocabulary hiện tại** nếu user/app đang muốn giữ nguyên.
- Thay vào đó, có thể **bổ sung thêm nhóm từ/cụm từ trả về** dưới dạng `Additional / Bonus Vocabulary`.

---

## 2. Nguyên tắc quan trọng

### 2.1. Không ép giảm core vocabulary

Trước đó có đề xuất giảm số lượng vocab core xuống 8–10 items để PDF gọn hơn. Tuy nhiên theo định hướng hiện tại:

> Không cần điều chỉnh giảm core vocabulary.

Thay đổi mới:

- Vẫn giữ số lượng core vocabulary hiện tại.
- Không tự loại bỏ các từ đã được app chọn nếu logic hiện tại cần giữ.
- Có thể bổ sung thêm các cụm/từ chất lượng cao hơn vào nhóm riêng.
- Không để phần bổ sung làm card chính bị dài.

### 2.2. Ưu tiên bổ sung phrase/collocation thay vì chỉ thêm word lẻ

Nếu cần thêm vocab trả về, ưu tiên:

- academic phrases
- collocations
- phrasal verbs
- noun phrases quan trọng
- idioms nếu có trong bài
- phrase có khả năng paraphrase trong IELTS

Ví dụ tốt hơn word lẻ:

```text
climate diplomacy
greenhouse gas emissions
halt deforestation
dire consequences
fossil fuel shock
vested interests
burgeoning green economy
wedded to fossil fuels
climate breakdown
```

Không nên chỉ thêm các từ quá phổ thông như:

```text
climate
species
plastic
activist
```

Các từ này vẫn có thể giữ nếu nằm trong core hiện tại, nhưng khi bổ sung thêm thì nên ưu tiên cụm có giá trị học cao hơn.

---

## 3. Cấu trúc PDF đề xuất

### 3.1. Cấu trúc tổng thể

PDF nên chia thành các section rõ ràng:

```text
Page 1:
- Title
- Topic / word count / reading time
- Short reading focus
- Highlight legend
- Article starts

Page 2:
- Article continues

Page 3+:
- Vocabulary to Learn
- Core Vocabulary cards
- Additional / Bonus Vocabulary cards

Final page:
- Quick Practice
- Answer Key / Review Checklist
```

### 3.2. Section nên có trong PDF

Bắt buộc:

```text
Article
Vocabulary to Learn
Quick Practice
```

Nên có:

```text
Highlight Legend
Core Vocabulary
Additional Vocabulary
Page number
Reading focus
```

Tùy chọn:

```text
Answer Key
Review Checklist
My Notes
```

---

## 4. Chỉnh phần article trong PDF

### 4.1. Giữ bài đọc dễ đọc hơn

Cần điều chỉnh:

- Tăng line-height nhẹ.
- Giới hạn chiều rộng paragraph.
- Thêm margin đủ thoáng.
- Chia đoạn rõ ràng.
- Thêm section title `Article`.
- Thêm page number.
- Không để text quá sát mép.

Gợi ý CSS:

```css
.article {
  font-size: 11.5pt;
  line-height: 1.55;
  max-width: 680px;
}

.article p {
  margin-bottom: 10px;
}

.page-header {
  margin-bottom: 16px;
}

.page-number {
  font-size: 9pt;
  color: #6b7280;
}
```

---

## 5. Chỉnh highlight trong bài

### 5.1. Vấn đề hiện tại

Highlight đang hữu ích nhưng có thể gây nhiễu nếu:

- Highlight quá nhiều từ phổ thông.
- Một từ lặp lại nhiều lần đều bị highlight.
- Highlight word lẻ trong khi phrase mới là thứ đáng học.
- Không có legend giải thích màu.

### 5.2. Quy tắc highlight mới

Agent/app cần áp dụng các rule sau:

```text
1. Ưu tiên highlight phrase/collocation hơn word lẻ.
2. Chỉ highlight lần xuất hiện đầu tiên hoặc câu quan trọng nhất.
3. Không highlight quá nhiều từ phổ thông.
4. Không highlight tất cả các lần lặp lại của cùng một từ.
5. Nếu phrase chứa word đã chọn, ưu tiên highlight phrase.
6. Nếu một word và một phrase overlap, chọn span dài hơn.
```

Ví dụ:

Thay vì highlight nhiều lần:

```text
climate
```

Nên highlight:

```text
climate diplomacy
climate crisis
climate breakdown
climate denial
```

### 5.3. Highlight legend

Thêm legend ở đầu bài:

```text
Highlight Guide
Blue: key vocabulary
Green: useful phrase / collocation
Orange: academic or IELTS-useful expression
```

Không cần quá nhiều màu. 2–3 màu là đủ.

---

## 6. Chỉnh vocabulary card

### 6.1. Card nên compact

Mỗi card nên ngắn, không biến thành dictionary entry dài.

Card chính chỉ nên có:

```text
word / phrase
part of speech
topic
priority
meaning in context
article context
useful patterns
IELTS paraphrases
```

Không bắt buộc hiển thị:

```text
long explanation
word family
quiz
detailed tone explanation
multiple examples
```

Các phần này có thể đưa vào `expanded view` trong app, hoặc bỏ khỏi PDF.

### 6.2. Đổi `Meaning` thành `Meaning in context`

Hiện tại nếu chỉ ghi `Meaning`, AI/dictionary dễ trả về nghĩa chung chung.

Nên đổi thành:

```text
Meaning in context:
```

Ví dụ:

```text
greenhouse gas emissions
Meaning in context:
gases released into the air that contribute to global warming
```

### 6.3. Context phải lấy đúng câu/cụm chứa từ

Vấn đề hiện tại:

```text
greenhouse gas emissions
In the article:
limit global heating
```

Cách này chưa tốt vì context không chứa cụm đang học.

Rule mới:

```text
article_context phải chứa chính xác word/phrase đang học.
Nếu câu quá dài, cắt thành excerpt ngắn 8–18 từ nhưng vẫn chứa từ/cụm đó.
Không dùng context chung chung.
```

Ví dụ tốt:

```text
In the article:
“plans to cut greenhouse gas emissions”
```

### 6.4. Card format đề xuất

```text
1. greenhouse gas emissions
phrase · Environment · Priority 8

Meaning in context:
gases released into the air that contribute to global warming

Article context:
“plans to cut greenhouse gas emissions”

Useful patterns:
cut / reduce greenhouse gas emissions

IELTS paraphrases:
carbon emissions · harmful gas releases · pollution output
```

### 6.5. Field giới hạn độ dài để tiết kiệm token

Agent cần tuân thủ giới hạn sau:

```text
meaning_in_context: max 18 words
article_context: max 18 words
useful_patterns: max 2 items
paraphrases: max 3 items
collocations: max 2 items
why_learn_this: optional, max 12 words
```

---

## 7. Core Vocabulary và Additional Vocabulary

### 7.1. Core Vocabulary

Core Vocabulary là nhóm vocab chính app đã chọn.

Rule:

```text
Không tự giảm số lượng core vocabulary.
Không tự thay đổi mạnh selection nếu không có yêu cầu.
Chỉ cải thiện nội dung card: context, meaning, paraphrases, patterns.
```

### 7.2. Additional / Bonus Vocabulary

Đây là nhóm bổ sung để làm tài liệu giàu hơn mà không phá cấu trúc core.

Dùng cho:

- phrase hay nhưng không nằm trong core
- collocation IELTS-useful
- phrasal verb
- idiom
- topic-specific terms
- proper noun/specialized term nếu có giá trị trong bài

Ví dụ:

```text
Additional Vocabulary
- high-water mark
- climate diplomacy
- halt deforestation
- dire consequences
- vested interests
- wedded to fossil fuels
- climate breakdown
```

### 7.3. Card cho Additional Vocabulary nên còn gọn hơn

Format đề xuất:

```text
Additional Vocabulary

high-water mark
= the most successful or advanced point
Context: “represented a high-water mark in climate diplomacy”

vested interests
= groups that benefit from keeping the current system
Context: “the vested interests of fossil fuel companies”
```

Không cần đầy đủ collocation/paraphrase cho tất cả additional items.

---

## 8. Practice section cuối PDF

### 8.1. Vì sao cần thêm practice

PDF hiện tại giống bản xuất nội dung. Để sinh động hơn, nên thêm phần luyện tập ngắn.

Practice giúp:

- Người học tương tác với vocabulary.
- Ôn lại nghĩa trong context.
- Luyện paraphrase kiểu IELTS Reading.
- Tăng giá trị của PDF như một study handout.

### 8.2. Practice không nên quá dài

Chỉ cần 5–8 câu.

Format đề xuất:

```text
Quick Practice

A. Match the phrase with its meaning
1. greenhouse gas emissions
2. vested interests
3. dire consequences

a. very serious results
b. gases that contribute to global warming
c. groups that benefit from the current situation

B. Fill in the blank
Governments agreed to cut __________ to slow global heating.

C. Paraphrase practice
“dire consequences” is closest in meaning to:
A. serious results
B. small improvements
C. unclear opinions
```

### 8.3. Answer key

Có thể đặt cuối PDF:

```text
Answer Key:
A: 1-b, 2-c, 3-a
B: greenhouse gas emissions
C: A
```

---

## 9. Layout cho vocabulary section

### 9.1. Dùng 2-column layout

Hiện tại mỗi card full width nên tốn nhiều trang. Với PDF, nên dùng 2-column card layout.

Gợi ý:

```css
.vocab-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.vocab-card {
  break-inside: avoid;
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
}
```

### 9.2. Tránh card bị cắt qua trang

Cần thêm:

```css
.vocab-card {
  page-break-inside: avoid;
  break-inside: avoid;
}
```

### 9.3. Visual hierarchy

Mỗi card cần rõ thứ bậc:

```text
word/phrase: lớn nhất
metadata: nhỏ hơn, màu nhạt
meaning: rõ, ngắn
context: italic hoặc background nhẹ
patterns/paraphrases: dạng chip hoặc inline
```

Gợi ý style:

```css
.vocab-title {
  font-size: 13pt;
  font-weight: 700;
}

.vocab-meta {
  font-size: 8.5pt;
  color: #6b7280;
}

.context-box {
  background: #f3f6ff;
  border-left: 3px solid #2563eb;
  padding: 6px 8px;
  border-radius: 6px;
}

.chip {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 999px;
  background: #eef2ff;
  font-size: 8.5pt;
}
```

---

## 10. Data schema thay đổi

### 10.1. Vocabulary card schema

```json
{
  "id": "uuid",
  "article_id": "uuid",
  "type": "word | phrase | collocation | phrasal_verb | idiom",
  "headword": "vigilance",
  "phrase": "level of vigilance",
  "display_text": "vigilance",
  "pos": "noun",
  "topic": "Environment",
  "priority": 8,
  "meaning_in_context": "careful attention to risks in a specific situation",
  "article_context": "her level of vigilance is harming our wellbeing",
  "useful_patterns": ["level of vigilance", "excessive vigilance"],
  "paraphrases": ["watchfulness", "alertness", "careful monitoring"],
  "section": "core",
  "source": "spacy+dictionary+ai"
}
```

### 10.2. Additional vocabulary schema

```json
{
  "id": "uuid",
  "article_id": "uuid",
  "type": "phrase",
  "display_text": "vested interests",
  "meaning_in_context": "groups that benefit from the current situation",
  "article_context": "the vested interests of fossil fuel companies",
  "section": "additional",
  "priority": 7,
  "source": "spacy_phrase_extraction"
}
```

### 10.3. Highlight span schema

```json
{
  "article_id": "uuid",
  "vocab_id": "uuid",
  "text": "greenhouse gas emissions",
  "start_char": 240,
  "end_char": 264,
  "highlight_type": "phrase",
  "color_group": "green",
  "is_first_occurrence": true
}
```

---

## 11. AI response constraints

### 11.1. Không để AI trả về text dài

Prompt cần yêu cầu AI trả JSON ngắn.

Ví dụ rule:

```text
Return compact JSON only.
Do not write long explanations.
meaning_in_context: max 18 words.
article_context: must contain the target word or phrase.
paraphrases: max 3.
useful_patterns: max 2.
Do not include example unless requested.
Do not include word family unless requested.
```

### 11.2. AI chỉ refine top candidates

Không gửi toàn bộ article để AI tạo full PDF.

Pipeline đúng:

```text
Article
→ spaCy candidate extraction
→ phrase/collocation detection
→ scoring
→ dictionary lookup
→ AI refine selected core + additional items
→ PDF renderer
```

### 11.3. Input cho AI nên nhỏ

Ví dụ:

```json
{
  "target": "greenhouse gas emissions",
  "type": "phrase",
  "sentence": "plans to cut greenhouse gas emissions, halt deforestation, protect nature and boost renewable energy",
  "topic": "Environment",
  "dictionary_definitions": [
    "gases that trap heat in the atmosphere"
  ],
  "candidate_paraphrases": [
    "carbon emissions",
    "harmful gas releases",
    "pollution output"
  ]
}
```

Expected output:

```json
{
  "meaning_in_context": "gases released into the air that contribute to global warming",
  "article_context": "plans to cut greenhouse gas emissions",
  "useful_patterns": ["cut greenhouse gas emissions", "reduce emissions"],
  "paraphrases": ["carbon emissions", "harmful gas releases", "pollution output"]
}
```

---

## 12. spaCy / NLP extraction changes related to PDF

### 12.1. Extract thêm phrase candidates

App cần extract không chỉ từ lẻ mà cả:

```text
single words
noun phrases
collocations
phrasal verbs
idioms
academic expressions
```

### 12.2. Pattern nên dùng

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
dire consequences
halt deforestation
boost renewable energy
vested interests
wedded to fossil fuels
phase out coal
```

### 12.3. Phrase selection rule

```text
If phrase contains a useful single word, prefer showing phrase as useful pattern.
Do not duplicate word and phrase as separate full cards unless both are important.
For PDF, phrase can be shown inside the word card or in Additional Vocabulary.
```

Example:

```text
Core card:
vigilance

Useful phrase:
level of vigilance
```

Not always necessary:

```text
Card 1: vigilance
Card 2: level of vigilance
```

---

## 13. PDF rendering checklist

Agent cần implement theo thứ tự ưu tiên:

```text
[ ] Fix article_context extraction so it always contains the target word/phrase.
[ ] Rename Meaning → Meaning in context.
[ ] Add highlight legend.
[ ] Prefer phrase highlight over repeated single-word highlight.
[ ] Prevent highlighting every occurrence of common words.
[ ] Add 2-column compact vocabulary layout.
[ ] Add page number and section headers.
[ ] Add Additional / Bonus Vocabulary section.
[ ] Keep Core Vocabulary count unchanged unless explicitly requested.
[ ] Add Quick Practice section.
[ ] Add Answer Key section.
[ ] Ensure cards do not split across pages.
[ ] Add clear visual hierarchy for word, metadata, meaning, context, paraphrases.
[ ] Keep AI output compact with max length constraints.
```

---

## 14. Definition of Done

PDF export is considered improved when:

```text
1. Article section is readable and not visually crowded.
2. Highlight colors have a legend.
3. Highlighting prioritizes useful phrases/collocations.
4. Vocabulary cards use Meaning in context.
5. Article context always contains the target word/phrase.
6. Core Vocabulary remains available and is not reduced by default.
7. Additional Vocabulary can be shown without bloating core cards.
8. Vocabulary section uses compact layout.
9. Quick Practice section exists.
10. PDF feels like a study handout, not just a raw export.
```

---

## 15. Suggested implementation order

### Phase 1 — Fix correctness

```text
1. Fix context extraction.
2. Fix overlap highlight logic.
3. Rename fields.
4. Add output length constraints.
```

### Phase 2 — Improve PDF readability

```text
1. Add section headers.
2. Add page numbers.
3. Add highlight legend.
4. Improve spacing, line-height, margins.
```

### Phase 3 — Improve vocabulary value

```text
1. Add phrase/collocation extraction.
2. Add Additional Vocabulary section.
3. Add useful patterns to card.
4. Keep core vocabulary unchanged.
```

### Phase 4 — Make PDF interactive

```text
1. Add Quick Practice.
2. Add Answer Key.
3. Add review checklist.
```

---

## 16. Final recommended PDF vocabulary structure

```text
Vocabulary to Learn

Core Vocabulary
1. greenhouse gas emissions
   phrase · Environment · Priority 8
   Meaning in context: gases released into the air that contribute to global warming
   Context: “plans to cut greenhouse gas emissions”
   Useful patterns: cut emissions · reduce emissions
   IELTS paraphrases: carbon emissions · harmful gas releases

2. biodiversity
   noun · Environment · Priority 7
   Meaning in context: the variety of living species in an ecosystem
   Context: “the closely related crisis of biodiversity”
   Useful patterns: biodiversity loss · protect biodiversity
   IELTS paraphrases: ecological diversity · species variety

Additional Vocabulary
- high-water mark: the most successful or advanced point
- vested interests: groups that benefit from the current system
- wedded to fossil fuels: strongly attached to using fossil fuels

Quick Practice
1. Match the phrases with their meanings.
2. Fill in the blanks.
3. Choose the closest paraphrase.
```
