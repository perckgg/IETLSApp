# Backend Progress Log

> Cập nhật: 2026-05-29

## Tổng quan

Backend IELTS Reading Coach App — FastAPI + Supabase + Multi-AI Provider.  
Thiết kế cho 10–20 người dùng (personal use).

---

## ✅ Hoàn thành

### 1. Backend Review & Quick Fixes (2026-05-29)

| Hạng mục | Chi tiết |
|----------|----------|
| Gemini API key exposure | Chuyển từ URL query param → `x-goog-api-key` header (`ai_provider_service.py`) |
| Parallel feed fetching | `article_discovery_service.py`: sequential → `asyncio.gather()` |
| Dead code removal | Xóa `groq_service.py` (không import ở đâu) |
| Pin dependencies | `requirements.txt` — pinned version ranges, xóa `streamlit`/`pandas` |
| .gitignore | Thêm pattern cho credential JSON |

### 2. spaCy Candidate Extraction Pipeline (Phase 1–3)

Tạo pipeline trích xuất vocab offline bằng spaCy, **không thay thế** AI mà bổ sung như pre-filter.

| File | Vai trò |
|------|---------|
| `services/extraction/__init__.py` | Package init |
| `services/extraction/candidate_schema.py` | Pydantic `Candidate` model |
| `services/extraction/candidate_extractor.py` | spaCy NLP: single words, noun phrases, collocations, phrasal verbs |
| `services/extraction/phrase_matcher_service.py` | PhraseMatcher cho idioms/academic phrases từ data files |
| `services/extraction/word_scorer.py` | Scoring: wordfreq difficulty + IELTS usefulness + context + phrase quality |
| `services/extraction/pipeline.py` | Orchestrator: extract → match → score → top-K |
| `data/phrase_lists/*.txt` | 4 file: academic_collocations, idioms, phrasal_verbs, ielts_topic_phrases |

### 3. Datamuse API Integration

| File | Vai trò |
|------|---------|
| `services/datamuse_service.py` | Free API client — synonyms, collocations (bigrams), related words |

- Không cần API key
- Dùng để enrich candidates trước khi gửi AI refine

### 4. Hybrid Analysis Mode (spaCy + AI Refine)

| File | Vai trò |
|------|---------|
| `services/extraction/ai_refiner.py` | `SpacyAIRefiner` — orchestrate hybrid flow |

**Flow:**
```
Article text
  → spaCy extract up to 24 candidates (local, no token cost)
  → Dictionary API + Datamuse enrich (definitions, synonyms, collocations)
  → AI refine với compact prompt (~2400 tokens max)
  → ArticleAnalysisResult
```

**Tích hợp:**
- `vocabulary_analyzer_service.py` — thêm `_analyze_hybrid()`, param `extraction_mode`
- `routes_articles.py` — endpoint nhận `extraction_mode=spacy_hybrid|ai_only`
- `frontend-next` — Reader Analyze và auto-analyze sau import gửi `extraction_mode=spacy_hybrid`
- Cache key tách biệt: `prompt_version = "v3_hybrid_r2"` vs `"v3"`
- Fallback: hybrid trả rỗng → tự động chuyển về `ai_only`
- `article_topic` được truyền từ DB record (topic hoặc title)
- Candidate recall pass: thêm pattern `NOUN + and/or + NOUN`, tăng top-K 15 → 24, tăng per-sentence cap 3 → 5, boost abstract/economy consequence terms.

### 5. Testing

| Suite | Số test | Status |
|-------|---------|--------|
| Existing tests | 35 | ✅ Pass |
| `test_spacy_extraction.py` | 19 | ✅ Pass |
| `test_hybrid_integration.py` | 7 | ✅ Pass |
| **Tổng** | **61** | **✅ All pass** |

---

## 📁 Cấu trúc file đã thay đổi

```
backend/src/app/
├── services/
│   ├── ai_provider_service.py        [modified] Gemini header fix
│   ├── article_discovery_service.py   [modified] parallel fetch
│   ├── vocabulary_analyzer_service.py [modified] hybrid mode + cache key
│   ├── datamuse_service.py            [new] Datamuse API client
│   └── extraction/
│       ├── __init__.py                [new]
│       ├── candidate_schema.py        [new]
│       ├── candidate_extractor.py     [new]
│       ├── phrase_matcher_service.py   [new]
│       ├── word_scorer.py             [new]
│       ├── pipeline.py                [new]
│       └── ai_refiner.py             [new]
├── data/phrase_lists/
│   ├── academic_collocations.txt      [new]
│   ├── idioms.txt                     [new]
│   ├── phrasal_verbs.txt              [new]
│   └── ielts_topic_phrases.txt        [new]
├── api/
│   └── routes_articles.py             [modified] extraction_mode param

backend/tests/
├── test_spacy_extraction.py           [new] 19 tests
└── test_hybrid_integration.py         [new] 7 tests

requirements.txt                       [modified] pin + spacy + en_core_web_sm + wordfreq
.gitignore                             [modified] credential patterns

[deleted] backend/src/app/services/groq_service.py
```

---

## 🔧 Cách sử dụng Hybrid Mode

```http
POST /api/articles/{id}/analyze?extraction_mode=spacy_hybrid&provider=groq
```

So với `ai_only` (default):
- **Token tiết kiệm hơn**: AI chỉ refine tối đa ~24 candidates thay vì đọc full article
- **Cache riêng**: không conflict với kết quả ai_only đã lưu
- **Fallback an toàn**: nếu spaCy không extract được → dùng ai_only

---

## 🚧 Chưa làm / Có thể mở rộng

| Hạng mục | Ghi chú |
|----------|---------|
| 2-step AI flow hoàn chỉnh | Hiện hybrid đã có extract → refine, nhưng chưa dùng ở production mặc định |
| `tone` field cho VocabularyCandidate | Guide đề xuất nhưng chưa thêm vào model |
| Datamuse caching in Supabase | Hiện gọi trực tiếp, chưa cache responses |
| Known words filter từ user vocabulary | `SpacyAIRefiner.analyze()` nhận `known_words` param nhưng chưa wire từ DB |
| Frontend toggle hybrid/AI-only | Reader hiện dùng hybrid mặc định; có thể thêm toggle/settings sau |

---

## 📊 Đánh giá Token Optimization (so với guide)

| Feature trong guide | Status |
|--------------------|--------|
| Dictionary cache (Free Dictionary API) | ✅ Đã có |
| JSON compact constraints (word limits) | ✅ Đã có |
| On-demand generation (background job) | ✅ Đã có |
| SRS / spaced repetition | ✅ Đã có (review system) |
| Chunking cho long articles | ✅ Đã có |
| Deduplication | ✅ Đã có |
| Datamuse API enrichment | ✅ Mới thêm |
| spaCy pre-filter (2-step) | ✅ Mới thêm |
| `tone` field | ❌ Chưa |
| Datamuse response caching | ❌ Chưa |

---

## Tech Notes

- Python command: `py` (Windows)
- spaCy model: `en_core_web_sm` (installed via pip wheel URL in requirements.txt)
- SSL: Corporate network cần `truststore` — đã inject ở `main.py` startup
- AI Providers: Groq, OpenRouter, Gemini, Cohere, HuggingFace (fallback chain)
- Scoring weights: difficulty=0.30, ielts_usefulness=0.25, context_importance=0.20, phrase_quality=0.15, user_unknown=0.10
