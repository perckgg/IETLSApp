# SKILL / GUIDE: Personal IELTS Reading App

> Mục tiêu: xây dựng một app cá nhân để luyện IELTS Reading, đọc bài, học từ vựng Eng-Eng, dùng Groq để phân tích từ/cụm từ nên học, lưu tiến độ trên Supabase, và có thể mở rộng thành hệ thống agent luyện các kỹ năng IELTS khác sau này.

---

## 0. Product Vision

### 0.1. Định vị sản phẩm

App này không phải platform thương mại ngay từ đầu. Đây là một **Personal IELTS Learning Workspace** cho một người dùng chính, nhưng database và source code vẫn được thiết kế đủ sạch để sau này mở rộng thành multi-user hoặc thêm agent luyện Writing, Listening, Speaking.

### 0.2. Core workflow

```text
Paste/import reading article
        ↓
Save article to Supabase
        ↓
Trigger Async Analyze article with Groq (Background Task)
        ↓
Poll Job Status until Completed
        ↓
Extract useful IELTS words/phrases (Structured JSON)
        ↓
Lookup Eng-Eng dictionary (Cache first)
        ↓
Highlight words in article
        ↓
Save words to personal vocabulary notebook (Normalize to DB on save)
        ↓
Review with flashcards / spaced repetition
        ↓
Track progress
```

### 0.3. Product principles

1. **Simple first**: làm app dùng được cho cá nhân trước, không over-engineer.
2. **Dictionary as source of truth**: từ điển Eng-Eng là nguồn nghĩa chuẩn; LLM chỉ phân tích ngữ cảnh và tạo ví dụ.
3. **AI results must be cached**: không gọi Groq lặp lại không cần thiết.
4. **Backend owns secrets**: Groq key, Supabase service key, dictionary key không được để ở frontend.
5. **Easy to customize**: code chia module rõ ràng để dễ thay dictionary provider, model Groq, giao diện Streamlit, hoặc thêm agent mới.
6. **Local-friendly, cloud-ready**: chạy local dễ, nhưng lưu dữ liệu trên Supabase để sau này mở rộng.

---

## 1. Technology Stack

### 1.1. Backend

```text
Framework: FastAPI
Language: Python 3.11+
Validation: Pydantic v2
Structured AI Outputs: instructor (hoặc Groq Native JSON Mode)
HTTP client: httpx
Database client: supabase-py
AI provider: Groq API
Dictionary provider: dictionaryapi.dev first; optional Cambridge/Oxford later
Testing: pytest
Lint/format: ruff
```

### 1.2. Frontend

```text
Framework: Streamlit
Reason: nhanh, gọn, phù hợp app cá nhân
Theme: Light mode mặc định
```

### 1.3. Database

```text
Supabase PostgreSQL
Storage optional
Auth optional for later
pgvector optional for future recommendation/semantic search
```

### 1.4. Deployment options

For personal use:

```text
Backend: local FastAPI / Railway / Render / Fly.io
Frontend: local Streamlit / Streamlit Community Cloud
Database: Supabase
```

Initial recommendation:

```text
Run backend + Streamlit locally.
Use Supabase hosted database.
```

---

## 2. Repository Structure

Codex should create and maintain this structure.

```text
ielts-reading-coach/
│
├── README.md
├── SKILL.md
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
│
├── backend/
│   ├── src/
│   │   └── app/
│   │       ├── main.py
│   │       ├── api/
│   │       │   ├── __init__.py
│   │       │   ├── routes_articles.py
│   │       │   ├── routes_dictionary.py
│   │       │   ├── routes_vocabulary.py
│   │       │   ├── routes_reviews.py
│   │       │   └── routes_ai.py
│   │       │
│   │       ├── core/
│   │       │   ├── __init__.py
│   │       │   ├── config.py
│   │       │   ├── constants.py
│   │       │   └── errors.py
│   │       │
│   │       ├── db/
│   │       │   ├── __init__.py
│   │       │   ├── supabase_client.py
│   │       │   └── repositories/
│   │       │       ├── articles_repo.py
│   │       │       ├── dictionary_repo.py
│   │       │       ├── vocabulary_repo.py
│   │       │       ├── reviews_repo.py
│   │       │       └── ai_jobs_repo.py
│   │       │
│   │       ├── models/
│   │       │   ├── __init__.py
│   │       │   ├── article.py
│   │       │   ├── dictionary.py
│   │       │   ├── vocabulary.py
│   │       │   ├── review.py
│   │       │   └── ai.py
│   │       │
│   │       ├── services/
│   │       │   ├── __init__.py
│   │       │   ├── article_service.py
│   │       │   ├── dictionary_service.py
│   │       │   ├── groq_service.py
│   │       │   ├── vocabulary_analyzer_service.py
│   │       │   ├── srs_service.py
│   │       │   └── agent_service.py
│   │       │
│   │       ├── agents/
│   │       │   ├── __init__.py
│   │       │   ├── base_agent.py
│   │       │   ├── reading_vocabulary_agent.py
│   │       │   ├── sentence_explainer_agent.py
│   │       │   └── future_agents.md
│   │       │
│   │       ├── prompts/
│   │       │   ├── vocabulary_extraction_prompt.md
│   │       │   ├── sentence_explanation_prompt.md
│   │       │   └── example_generation_prompt.md
│   │       │
│   │       └── utils/
│   │           ├── __init__.py
│   │           ├── text_processing.py
│   │           ├── json_utils.py
│   │           └── time_utils.py
│   │
│   └── tests/
│       ├── test_text_processing.py
│       ├── test_srs_service.py
│       ├── test_dictionary_service.py
│       └── test_api_smoke.py
│
├── frontend/
│   ├── streamlit_app.py
│   ├── .streamlit/
│   │   └── config.toml
│   ├── pages/
│   │   ├── 1_Read.py
│   │   ├── 2_Vocabulary.py
│   │   ├── 3_Review.py
│   │   ├── 4_AI_Tools.py
│   │   └── 5_Settings.py
│   └── ui/
│       ├── api_client.py
│       ├── components.py
│       └── state.py
│
├── supabase/
│   ├── schema.sql
│   ├── seed.sql
│   └── policies.sql
│
└── docs/
    ├── api_contract.md
    ├── database_design.md
    ├── prompts.md
    ├── phases.md
    └── future_agent_roadmap.md
```

---

## 3. Environment Variables

Create `.env.example`.

```env
# FastAPI
APP_ENV=development
APP_NAME=ielts-reading-coach
API_PREFIX=/api
BACKEND_CORS_ORIGINS=http://localhost:8501,http://127.0.0.1:8501

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_DEFAULT_USER_ID=00000000-0000-0000-0000-000000000000

# Groq
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=llama-3.3-70b-versatile
GROQ_TEMPERATURE=0.2
GROQ_MAX_TOKENS=4096

# Dictionary
DICTIONARY_PROVIDER=dictionaryapi_dev
DICTIONARY_API_BASE_URL=https://api.dictionaryapi.dev/api/v2/entries/en

# Frontend
FASTAPI_BASE_URL=http://localhost:8000/api
```

Rules:

- Never commit `.env`.
- Streamlit must call FastAPI, not Groq directly.
- FastAPI owns external provider keys.
- For personal mode, use `SUPABASE_DEFAULT_USER_ID` as a stable pseudo-user ID until real auth is added.

---

## 4. Supabase Database Design

### 4.1. Design direction

Even though the app is personal, include `user_id` in learning tables so the system can later support multiple users.

Use UUID primary keys.

Use `jsonb` for raw provider responses and AI outputs. để tối ưu hóa hiệu năng tra cứu trước khi chuẩn hóa dữ liệu thực tế.

### 4.2. Core schema

Create `supabase/schema.sql`.

```sql
create extension if not exists pgcrypto;

-- Optional app user profile.
-- For personal mode, use one static UUID from env.
create table if not exists app_profiles (
    id uuid primary key default gen_random_uuid(),
    display_name text,
    target_band numeric default 8.5,
    current_band numeric,
    daily_word_goal integer default 10,
    daily_article_goal integer default 1,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

create table if not exists articles (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references app_profiles(id) on delete set null,
    title text not null,
    content text not null,
    source_url text,
    source_name text,
    topic text,
    level_label text,
    estimated_ielts_band numeric,
    word_count integer,
    reading_time_minutes integer,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

create table if not exists article_paragraphs (
    id uuid primary key default gen_random_uuid(),
    article_id uuid not null references articles(id) on delete cascade,
    paragraph_index integer not null,
    content text not null,
    created_at timestamptz default now(),
    unique(article_id, paragraph_index)
);

create table if not exists dictionary_entries (
    id uuid primary key default gen_random_uuid(),
    lemma text not null,
    word text not null,
    part_of_speech text,
    phonetic text,
    audio_url text,
    cefr_level text,
    short_definition text,
    created_at timestamptz default now(),
    updated_at timestamptz default now(),
    unique(lemma, part_of_speech)
);

create table if not exists dictionary_senses (
    id uuid primary key default gen_random_uuid(),
    entry_id uuid not null references dictionary_entries(id) on delete cascade,
    sense_order integer default 1,
    definition_en text not null,
    example_en text,
    synonyms text[],
    antonyms text[],
    source_provider text,
    created_at timestamptz default now()
);

create table if not exists dictionary_cache (
    id uuid primary key default gen_random_uuid(),
    provider text not null,
    query text not null,
    response_json jsonb not null,
    created_at timestamptz default now(),
    unique(provider, query)
);

create table if not exists ai_analysis_jobs (
    id uuid primary key default gen_random_uuid(),
    article_id uuid references articles(id) on delete cascade,
    job_type text not null default 'vocabulary_extraction',
    provider text not null default 'groq',
    model text,
    status text not null default 'pending',
    prompt_version text default 'v1',
    request_payload jsonb,
    result_json jsonb,
    error_message text,
    created_at timestamptz default now(),
    completed_at timestamptz
);

create table if not exists article_vocabulary_candidates (
    id uuid primary key default gen_random_uuid(),
    article_id uuid not null references articles(id) on delete cascade,
    dictionary_entry_id uuid references dictionary_entries(id) on delete set null,
    word_or_phrase text not null,
    lemma text,
    part_of_speech text,
    original_sentence text,
    paragraph_index integer,
    priority_score integer check (priority_score >= 1 and priority_score <= 10),
    reason text,
    ielts_topic text,
    simple_explanation text,
    collocations jsonb,
    example_sentences jsonb,
    paraphrases jsonb,
    created_at timestamptz default now(),
    unique(article_id, word_or_phrase, original_sentence)
);

create table if not exists user_vocabulary (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references app_profiles(id) on delete cascade,
    dictionary_entry_id uuid references dictionary_entries(id) on delete set null,
    source_article_id uuid references articles(id) on delete set null,
    word_or_phrase text not null,
    lemma text,
    part_of_speech text,
    definition_en text,
    definition_vi text,
    saved_sentence text,
    personal_note text,
    ielts_topic text,
    difficulty integer default 3 check (difficulty >= 1 and difficulty <= 5),
    status text default 'new',
    created_at timestamptz default now(),
    updated_at timestamptz default now(),
    unique(user_id, word_or_phrase)
);

create table if not exists vocabulary_reviews (
    id uuid primary key default gen_random_uuid(),
    user_vocabulary_id uuid not null references user_vocabulary(id) on delete cascade,
    rating text not null check (rating in ('again', 'hard', 'good', 'easy')),
    reviewed_at timestamptz default now(),
    next_review_at timestamptz,
    interval_days integer default 1,
    ease_factor numeric default 2.5
);

create table if not exists user_article_progress (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references app_profiles(id) on delete cascade,
    article_id uuid references articles(id) on delete cascade,
    progress_percent integer default 0 check (progress_percent >= 0 and progress_percent <= 100),
    time_spent_seconds integer default 0,
    completed boolean default false,
    last_read_at timestamptz default now(),
    unique(user_id, article_id)
);

create table if not exists app_settings (
    key text primary key,
    value jsonb not null,
    updated_at timestamptz default now()
);
```

### 4.3. Future agent tables

Add later when building multi-skill IELTS agents.

```sql
create table if not exists agent_sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references app_profiles(id) on delete cascade,
    agent_type text not null,
    title text,
    metadata jsonb,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

create table if not exists agent_messages (
    id uuid primary key default gen_random_uuid(),
    session_id uuid not null references agent_sessions(id) on delete cascade,
    role text not null check (role in ('system', 'user', 'assistant', 'tool')),
    content text not null,
    metadata jsonb,
    created_at timestamptz default now()
);
```

---

## 5. Backend API Contract

All routes should be under `/api`.

### 5.1. Health

```http
GET /api/health
```

Response:

```json
{
  "status": "ok",
  "app": "ielts-reading-coach"
}
```

### 5.2. Articles

```http
POST /api/articles
GET /api/articles
GET /api/articles/{article_id}
DELETE /api/articles/{article_id}
POST /api/articles/{article_id}/analyze
GET /api/articles/jobs/{job_id}
GET /api/articles/{article_id}/vocabulary-candidates
```

Create article request:

```json
{
  "title": "Why Sleep Matters",
  "content": "Full article text here...",
  "source_url": "https://example.com/article",
  "source_name": "Example",
  "topic": "Health"
}
```
Analyze article request (Trả về trạng thái pending ngay lập tức để xử lý nền - Background Task):
POST /api/articles/{article_id}/analyze?force=false
```json
{
  "job_id": "uuid-v4-xxxx",
  "article_id": "uuid-v4-yyyy",
  "status": "pending",
  "message": "AI analysis job scheduled successfully."
}
```
Analyze article response:

```json
{
  "job_id": "uuid",
  "article_id": "uuid",
  "status": "completed",
  "candidates_count": 15
}
```
Check Job Status (Polling endpoint cho Frontend):
```http
GET /api/articles/jobs/{job_id}
```
Response:
```json
{
  "job_id": "uuid-v4-xxxx",
  "article_id": "uuid-v4-yyyy",
  "status": "completed",
  "candidates_count": 15,
  "completed_at": "2026-05-20T11:00:00Z"
}
```
### 5.3. Dictionary

```http
GET /api/dictionary/lookup?word=mitigate
```

Response:

```json
{
  "word": "mitigate",
  "lemma": "mitigate",
  "part_of_speech": "verb",
  "phonetic": "/ˈmɪtɪɡeɪt/",
  "definitions": [
    {
      "definition_en": "to make something less harmful, unpleasant, or bad",
      "example_en": "Measures need to be taken to mitigate the environmental effects."
    }
  ],
  "source_provider": "dictionaryapi_dev",
  "cached": true
}
```

### 5.4. Vocabulary

```http
POST /api/vocabulary/save
GET /api/vocabulary
PATCH /api/vocabulary/{vocab_id}
DELETE /api/vocabulary/{vocab_id}
```

Save request:

```json
{
  "word_or_phrase": "mitigate",
  "lemma": "mitigate",
  "part_of_speech": "verb",
  "definition_en": "to make something less harmful or serious",
  "saved_sentence": "Governments need to mitigate climate risks.",
  "source_article_id": "uuid",
  "ielts_topic": "Environment"
}
```

### 5.5. Reviews

```http
GET /api/reviews/today
POST /api/reviews/{user_vocabulary_id}/answer
```

Review answer request:

```json
{
  "rating": "good"
}
```

### 5.6. AI tools

```http
POST /api/ai/explain-sentence
POST /api/ai/generate-examples
POST /api/ai/paraphrases
```

Explain sentence request:

```json
{
  "sentence": "Although renewable energy has become more affordable, many countries still rely heavily on fossil fuels.",
  "context": "Article about climate change and energy policy."
}
```

---

## 6. Backend Implementation Rules for Codex

### 6.1. General coding rules

1. Use typed Pydantic request/response models.
2. Keep route handlers thin.
3. Put business logic in services.
4. Put Supabase queries in repository classes/functions.
5. Handle external API errors gracefully.
6. Return clear error messages but never leak secrets.
7. Add tests for text processing and SRS at minimum.
8. Keep functions small and easy to replace.
9. Avoid hardcoding provider-specific logic directly in routes.

### 6.2. Config

`backend/src/app/core/config.py` should use `pydantic-settings`.

Settings fields:

```python
APP_ENV
APP_NAME
API_PREFIX
BACKEND_CORS_ORIGINS
SUPABASE_URL
SUPABASE_ANON_KEY
SUPABASE_SERVICE_ROLE_KEY
SUPABASE_DEFAULT_USER_ID
GROQ_API_KEY
GROQ_MODEL
GROQ_TEMPERATURE
GROQ_MAX_TOKENS
DICTIONARY_PROVIDER
DICTIONARY_API_BASE_URL
```

### 6.3. Supabase client

Create two clients if needed:

```text
anon client: for public-like reads if RLS is enabled
service client: backend trusted operations
```

For personal app, use service client in backend only.

Never expose `SUPABASE_SERVICE_ROLE_KEY` to Streamlit UI.

---

## 7. AI Design with Groq

### 7.1. Groq responsibility

Groq should be used for:

1. Extracting IELTS-worthy vocabulary.
2. Explaining words in context.
3. Generating IELTS-style examples.
4. Generating collocations and paraphrases.
5. Explaining difficult sentences.
6. Later: agent workflows for Writing, Speaking, Listening.

Groq should not be used as the only dictionary source.

### 7.2. Vocabulary extraction prompt

Store in `backend/src/app/prompts/vocabulary_extraction_prompt.md`.

```text
You are an IELTS Reading vocabulary coach.

The learner currently targets IELTS Reading band {{TARGET_BAND}}. 

Analyze the following reading passage and extract useful academic words and phrases that are crucial for achieving this specific band score.
Prioritize:
- B2-C1 academic vocabulary suitable for the target band.
- Common IELTS Reading signposts, collocations, and phrases (not just single words).
- Words useful for understanding arguments, causes, effects, contrast, and evidence.

Avoid:
- Super basic words (A1-B1) or extremely obscure jargon unless defined in the text.

... (Giữ nguyên phần schema JSON bên dưới)

Return JSON only with this schema:
{
  "article_level": "string",
  "estimated_ielts_band": number,
  "recommended_words": [
    {
      "word_or_phrase": "string",
      "lemma": "string",
      "part_of_speech": "string",
      "priority_score": number,
      "reason": "string",
      "ielts_topic": "string",
      "original_sentence": "string",
      "paragraph_index": number,
      "simple_explanation": "string",
      "collocations": ["string"],
      "example_sentences": ["string"],
      "paraphrases": ["string"]
    }
  ]
}

Passage:
{{ARTICLE_TEXT}}
```

### 7.3. Sentence explanation prompt

```text
You are an IELTS Reading tutor.
Explain the sentence in simple English.
Break it down into:
1. Main idea
2. Important clauses
3. Connectors or contrast words
4. Difficult vocabulary
5. A simpler version

Return concise JSON only.

Sentence:
{{SENTENCE}}

Context:
{{CONTEXT}}
```

### 7.4. Structured output rule

Implementation should try to request JSON output. Then:

1. Parse JSON strictly.
2. If parsing fails, run a repair function once.
3. If still fails, save failed job in `ai_analysis_jobs` with `status='failed'`.
4. Never silently discard failed AI output.

### 7.5. AI caching

Before calling Groq for article analysis:

```text
Check latest completed ai_analysis_jobs for article_id + job_type + model + prompt_version.
If exists, return cached result unless force=true.
```

Endpoint:

```http
POST /api/articles/{article_id}/analyze?force=false
```

---

## 8. Dictionary Integration

### 8.1. Provider interface

Create `DictionaryProvider` abstraction.

```python
class DictionaryProvider(Protocol):
    async def lookup(self, word: str) -> DictionaryLookupResult:
        ...
```

### 8.2. MVP provider

Use `dictionaryapi.dev` first.

Flow:

```text
lookup(word)
  ↓
check dictionary_cache (Dựa trên query & provider)
  ↓
if cache exists:
    Trả về raw JSON lưu trong cache cho Frontend render lập tức
if not:
    Gọi API ngoài (dictionaryapi.dev)
      ↓
    Lưu nguyên bản raw JSON vào dictionary_cache
      ↓
    Trả về raw JSON về UI
```

### 8.3. Normalized dictionary model

```json
{
  "word": "mitigate",
  "lemma": "mitigate",
  "part_of_speech": "verb",
  "phonetic": "/ˈmɪtɪɡeɪt/",
  "audio_url": null,
  "definitions": [
    {
      "definition_en": "to make something less harmful or serious",
      "example_en": "Action is needed to mitigate the effects of climate change.",
      "synonyms": ["reduce", "lessen"],
      "antonyms": []
    }
  ]
}
```

---

## 9. Spaced Repetition System

### 9.1. MVP algorithm

Use simple SM-2 inspired logic.

Ratings:

```text
again → review tomorrow, interval = 1
hard  → interval = max(1, previous_interval * 1.2)
good  → interval = max(2, previous_interval * 2.0)
easy  → interval = max(4, previous_interval * 2.8)
```

Pseudo-code:

```python
def calculate_next_review(rating, previous_interval_days, ease_factor):
    if rating == "again":
        return interval=1, ease=max(1.3, ease_factor - 0.2)
    if rating == "hard":
        return interval=max(1, round(previous_interval_days * 1.2)), ease=max(1.3, ease_factor - 0.1)
    if rating == "good":
        return interval=max(2, round(previous_interval_days * ease_factor)), ease=ease_factor
    if rating == "easy":
        return interval=max(4, round(previous_interval_days * (ease_factor + 0.3))), ease=ease_factor + 0.15
```

### 9.2. Review queue

`GET /api/reviews/today` should return words where:

```sql
next_review_at is null or next_review_at <= now()
```

For new words without review history, show them first.

---

## 10. Streamlit Frontend Design

### 10.1. App pages

```text
Home
Read
Vocabulary
Review
AI Tools
Settings
```

### 10.2. Light theme

Create `frontend/.streamlit/config.toml`.

```toml
[theme]
base = "light"
primaryColor = "#2563EB"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F8FAFC"
textColor = "#111827"
font = "sans serif"
```

### 10.3. UI principles

1. Keep layout clean and minimal.
2. Use cards for article/vocab items.
3. Avoid too many colors.
4. Put main actions near the content:
   - Analyze article
   - Save word
   - Explain sentence
   - Review today
5. Use session state for selected article and temporary UI state.
6. All data operations go through FastAPI client.

### 10.4. Read page

Features:

```text
- Add article by paste text
- List recent articles
- Open article
- Show article metadata
- Button: Analyze with AI
- Show vocabulary candidates beside article
- Save selected word
- Explain selected sentence
```

Simple layout:

```text
Left column: Article content
Right column: AI vocabulary candidates
```

### 10.5. Vocabulary page

Features:

```text
- Search saved words
- Filter by topic/status/difficulty
- Show definition, example, collocations
- Update status: new / learning / mastered
- Add personal note
```

### 10.6. Review page

Features:

```text
- Show one flashcard at a time
- Front: word/phrase
- Back: definition + example + saved sentence
- Buttons: Again / Hard / Good / Easy
- Show review count today
```

### 10.7. AI Tools page

Features:

```text
- Explain sentence
- Generate examples for word
- Generate paraphrases
- Simplify paragraph
```

### 10.8. Settings page

Features:

```text
- API base URL
- Target band
- Default Groq model display
- Dictionary provider display
- Export vocabulary to CSV
```

Do not display secret keys in UI unless explicitly using local-only advanced mode.

---

## 11. Development Phases

## Phase 0: Project Bootstrap

### Goal

Create a runnable empty project with FastAPI, Streamlit, Supabase config, and basic health check.

### Tasks

1. Create repo structure.
2. Add `.env.example`.
3. Add `requirements.txt` and `requirements-dev.txt`.
4. Implement FastAPI app with `/api/health`.
5. Implement Streamlit Home page that calls `/api/health`.
6. Add README commands.

### Acceptance criteria

```text
uvicorn backend.src.app.main:app --reload
streamlit run frontend/streamlit_app.py
```

Health status appears in Streamlit.

---

## Phase 1: Supabase Schema + Repositories

### Goal

Create Supabase schema and repository layer.

### Tasks

1. Add `supabase/schema.sql`.
2. Create Supabase client in backend.
3. Implement repositories:
   - articles_repo
   - dictionary_repo
   - vocabulary_repo
   - reviews_repo
   - ai_jobs_repo
4. Add smoke test for Supabase connection.
5. Seed one default profile for personal mode.

### Acceptance criteria

Backend can create/read article rows from Supabase.

---

## Phase 2: Article Management

### Goal

User can add, list, read, and delete reading articles.

### Backend tasks

1. Create Pydantic models:
   - ArticleCreate
   - ArticleRead
   - ArticleListItem
2. Implement endpoints:
   - POST `/api/articles`
   - GET `/api/articles`
   - GET `/api/articles/{id}`
   - DELETE `/api/articles/{id}`
3. Implement text utilities:
   - count words
   - split paragraphs
   - estimate reading time
4. Save paragraphs into `article_paragraphs`.

### Frontend tasks

1. Add article form.
2. Show article list.
3. Open selected article.
4. Display word count and estimated reading time.

### Acceptance criteria

You can paste an article, save it, reopen it, and see the content in Streamlit.

---

## Phase 3: Dictionary Lookup

### Goal

User can look up Eng-Eng meaning for a word and cache results.

### Backend tasks

1. Implement dictionary provider interface.
2. Implement dictionaryapi.dev provider.
3. Implement dictionary cache logic.
4. Normalize provider response.
5. Save normalized entry to:
   - dictionary_entries
   - dictionary_senses
6. Implement endpoint:
   - GET `/api/dictionary/lookup?word=...`

### Frontend tasks

1. Add lookup box in Vocabulary or AI Tools page.
2. Display definitions, phonetic, examples, synonyms.

### Acceptance criteria

Looking up the same word twice uses cached data.

---

## Phase 4: Groq Article Vocabulary Analysis

### Goal

Analyze an article and extract IELTS-worthy words/phrases.

### Backend tasks

1. Implement `GroqService`.
2. Implement prompt loading from markdown files.
3. Implement JSON parsing and validation.
4. Create `VocabularyAnalyzerService`.
5. Save job to `ai_analysis_jobs`.
6. Save candidates to `article_vocabulary_candidates`.
7. Implement endpoint:
   - POST `/api/articles/{article_id}/analyze?force=false`
   - GET `/api/articles/{article_id}/vocabulary-candidates`
8. Add safeguards:
   - max article length
   - chunk if too long
   - cache by article/model/prompt version

### Frontend tasks

1. Add Analyze button on Read page.
2. Show loading spinner.
3. Show candidate list with:
   - word/phrase
   - priority score
   - reason
   - original sentence
   - explanation
   - collocations
   - examples
4. Add Save button for each candidate.

### Acceptance criteria

After analysis, the app shows 10-20 recommended words/phrases for the article.

---

## Phase 5: Vocabulary Notebook

### Goal

User can save vocabulary and manage learning status.

### Backend tasks

1. Implement save vocabulary endpoint.
2. Implement list/filter saved vocabulary.
3. Implement update vocabulary status/note/difficulty.
4. Implement delete vocabulary.

Endpoints:

```text
POST /api/vocabulary/save
GET /api/vocabulary
PATCH /api/vocabulary/{id}
DELETE /api/vocabulary/{id}
```

### Frontend tasks

1. Vocabulary page with table/cards.
2. Filters:
   - topic
   - status
   - difficulty
   - search text
3. Show detail panel.
4. Edit personal note and status.

### Acceptance criteria

Saved words persist in Supabase and can be filtered/searched.

---

## Phase 6: Flashcard Review

### Goal

User can review saved words using spaced repetition.

### Backend tasks

1. Implement SRS service.
2. Implement review queue endpoint.
3. Implement submit rating endpoint.
4. Update next review date.

Endpoints:

```text
GET /api/reviews/today
POST /api/reviews/{user_vocabulary_id}/answer
```

### Frontend tasks

1. Review page with flashcard.
2. Show front/back toggle.
3. Rating buttons:
   - Again
   - Hard
   - Good
   - Easy
4. Show progress for current review session.

### Acceptance criteria

After rating a word, it disappears from today's queue and receives a future `next_review_at`.

---

## Phase 7: AI Tools for Reading

### Goal

Add small AI utilities useful for reading.

### Backend tasks

Endpoints:

```text
POST /api/ai/explain-sentence
POST /api/ai/generate-examples
POST /api/ai/paraphrases
POST /api/ai/simplify-paragraph
```

### Frontend tasks

AI Tools page:

```text
- Sentence explainer
- Example generator
- Paraphrase generator
- Paragraph simplifier
```

### Acceptance criteria

User can paste a sentence and receive a simple explanation with main idea and grammar breakdown.

---

## Phase 8: Progress Dashboard

### Goal

Show learning progress.

### Backend tasks

Implement summary endpoint:

```text
GET /api/progress/summary
```

Return:

```json
{
  "articles_count": 12,
  "saved_words_count": 180,
  "review_due_count": 25,
  "mastered_words_count": 60,
  "topics": [
    {"topic": "Environment", "count": 42}
  ]
}
```

### Frontend tasks

Home page dashboard:

```text
- Articles read
- Saved words
- Reviews due today
- Mastered words
- Topic breakdown
```

### Acceptance criteria

Home gives a quick overview of reading and vocabulary progress.

---

## Phase 9: Export / Backup

### Goal

Make personal data portable.

### Tasks

1. Export vocabulary to CSV.
2. Export vocabulary to Anki-compatible CSV.
3. Export articles to JSON.
4. Optional: import vocabulary CSV.

### Acceptance criteria

User can download vocabulary and import it into Anki or keep as backup.

---

## Phase 10: Future Agent Expansion

### Goal

Prepare architecture for multi-skill IELTS agent features.

### Future agents

```text
Reading Vocabulary Agent
- Already in MVP.
- Extract words, explain sentence, generate examples.

Reading Question Agent
- Generate IELTS-style questions from article.
- Types: T/F/NG, Matching Headings, MCQ, Summary Completion.

Writing Feedback Agent
- User submits Task 1/Task 2 writing.
- Agent gives feedback by IELTS criteria.
- Tracks grammar/vocab/coherence errors.

Speaking Practice Agent
- Generates Part 1/2/3 questions.
- Stores user's answer transcript.
- Gives feedback on fluency, vocabulary, grammar.

Listening Transcript Agent
- User imports transcript/audio later.
- Agent creates gap-fill, keyword, paraphrase practice.
```

### Agent architecture

Create base interface:

```python
class BaseAgent:
    name: str
    agent_type: str

    async def run(self, input_data: dict) -> dict:
        raise NotImplementedError
```

Each agent should:

1. Have a clear input schema.
2. Have a clear output schema.
3. Save session/messages if needed.
4. Use prompt files, not hardcoded long prompts.
5. Cache expensive outputs when possible.

---

## 12. Requirements Files

### 12.1. `requirements.txt`

```txt
fastapi
uvicorn[standard]
pydantic
pydantic-settings
python-dotenv
supabase
httpx
groq
streamlit
pandas
python-multipart
```

### 12.2. `requirements-dev.txt`

```txt
pytest
pytest-asyncio
ruff
mypy
```

---

## 13. Run Commands

### 13.1. Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
```

### 13.2. Run backend

```bash
uvicorn backend.src.app.main:app --reload --host 0.0.0.0 --port 8000
```

### 13.3. Run frontend

```bash
streamlit run frontend/streamlit_app.py
```

### 13.4. Test

```bash
pytest backend/tests
ruff check .
```

---

## 14. Codex Working Instructions

Use this section as direct guidance for Codex.

### 14.1. Before coding

Codex should:

1. Read this guide.
2. Implement one phase at a time.
3. Avoid adding features outside the current phase unless necessary.
4. Keep code simple and replaceable.
5. Preserve folder structure.

### 14.2. During coding

Codex should:

1. Add/update tests when adding logic.
2. Keep API models explicit.
3. Use async for external HTTP calls.
4. Handle errors with meaningful exceptions.
5. Add comments only where they clarify non-obvious logic.
6. Avoid leaking secrets in logs.
7. Keep prompts in markdown files.
8. Keep UI logic separate from API client logic.

### 14.3. After coding each phase

Codex should provide:

```text
1. Files changed
2. What was implemented
3. How to run/test it
4. Known limitations
5. Next recommended phase
```

---

## 15. Suggested Codex Prompts by Phase

### Prompt for Phase 0

```text
Implement Phase 0 from SKILL.md.
Create the project structure, FastAPI health endpoint, Streamlit home page, .env.example, requirements files, and README run instructions.
Keep the implementation minimal and runnable.
```

### Prompt for Phase 1

```text
Implement Phase 1 from SKILL.md.
Add Supabase schema.sql, config loading, Supabase client, and repository skeletons.
Add a smoke test or simple function to verify backend can connect to Supabase.
Do not implement article UI yet except what already exists.
```

### Prompt for Phase 2

```text
Implement Phase 2 from SKILL.md.
Add article CRUD endpoints, Pydantic models, text utilities for word count and paragraph splitting, and Streamlit UI for adding/listing/opening articles.
Use repository layer for database access.
```

### Prompt for Phase 3

```text
Implement Phase 3 from SKILL.md.
Add dictionary lookup with provider abstraction, dictionaryapi.dev provider, caching in Supabase, normalization, and Streamlit lookup UI.
Include tests for normalization with sample provider response.
```

### Prompt for Phase 4

```text
Implement Phase 4 from SKILL.md.
Add GroqService, vocabulary extraction prompt loading, JSON parsing/validation, ai_analysis_jobs persistence, article_vocabulary_candidates persistence, and Streamlit Analyze button with candidate display.
Do not call Groq from frontend.
```

### Prompt for Phase 5

```text
Implement Phase 5 from SKILL.md.
Add vocabulary save/list/update/delete endpoints and Streamlit Vocabulary page with filters and editable notes/status.
```

### Prompt for Phase 6

```text
Implement Phase 6 from SKILL.md.
Add SRS review logic, review queue endpoint, submit rating endpoint, and Streamlit flashcard page.
Include tests for SRS interval calculation.
```

### Prompt for Phase 7

```text
Implement Phase 7 from SKILL.md.
Add AI tools endpoints for sentence explanation, example generation, paraphrases, and paragraph simplification. Add Streamlit AI Tools page.
Use prompt files and GroqService.
```

### Prompt for Phase 8

```text
Implement Phase 8 from SKILL.md.
Add progress summary endpoint and Streamlit dashboard cards. Keep charts simple and useful.
```

### Prompt for Phase 9

```text
Implement Phase 9 from SKILL.md.
Add export vocabulary to CSV and Anki-compatible CSV from Streamlit.
Make sure exported files include word, definition, example, topic, status, and personal note.
```

### Prompt for Phase 10

```text
Implement Phase 10 foundation from SKILL.md.
Add BaseAgent, ReadingVocabularyAgent, SentenceExplainerAgent, and placeholder docs for future Writing/Speaking/Listening agents. Do not overbuild agent orchestration yet.
```

---

## 16. Data Validation Rules

### Article

- `title` required.
- `content` required.
- Minimum content length: 200 characters.
- Maximum content length for single Groq request should be configurable.
- If article is too long, chunk by paragraphs.

### Vocabulary

- `word_or_phrase` required.
- `definition_en` should be preferred from dictionary provider.
- `simple_explanation` can come from Groq.
- `priority_score` must be 1-10.
- `status` must be one of:

```text
new
learning
reviewing
mastered
ignored
```

### Review rating

Must be one of:

```text
again
hard
good
easy
```

---

## 17. Error Handling

### External API failures

Dictionary API failure:

```json
{
  "detail": "Dictionary lookup failed. Please try again or use AI explanation only."
}
```

Groq failure:

```json
{
  "detail": "AI analysis failed. The failed job was saved for debugging."
}
```

### JSON parsing failure

Save the raw response in `ai_analysis_jobs.error_message` or `result_json.raw_response` if safe.

### Supabase failure

Return a generic message to frontend, log detailed error on backend.

---

## 18. Security and Cost Control

1. Do not expose Groq key in Streamlit.
2. Do not expose Supabase service role key in Streamlit.
3. Cache dictionary responses.
4. Cache AI analysis jobs.
5. Add `force=true` only when user intentionally wants re-analysis.
6. Add article length limits.
7. Avoid logging full API keys or long user content.
8. Use `.env` for all secrets.

---

## 19. Future Enhancements

### Reading enhancements

```text
- Generate IELTS Reading questions from articles
- Highlight evidence for answers
- Create topic-based reading paths
- Recommend articles based on weak vocabulary topics
- Import article from URL
- Browser extension to save article
```

### Vocabulary enhancements

```text
- Export to Anki
- Word family view: analyze, analysis, analytical
- Collocation bank
- Synonym/paraphrase trainer
- Common IELTS trap words
```

### Agent enhancements

```text
- Writing Task 2 feedback agent
- Speaking Part 2 cue card agent
- Listening transcript gap-fill generator
- Study planner agent
- Weekly progress reflection agent
```

### Technical enhancements

```text
- Supabase Auth
- pgvector for semantic article search
- Background jobs for long analysis
- Docker Compose
- CI with pytest + ruff
```

---

## 20. Definition of Done

A phase is done only when:

1. Feature works from Streamlit UI or API.
2. Data is persisted in Supabase if applicable.
3. Errors are handled reasonably.
4. Existing functionality still runs.
5. README or docs are updated if commands changed.
6. Any important logic has tests.

---

## 21. MVP Final Scope

The MVP is complete when the app can:

```text
1. Add a reading article
2. Display article cleanly
3. Analyze article with Groq
4. Extract IELTS-worthy vocabulary
5. Lookup Eng-Eng definitions
6. Save vocabulary to notebook
7. Review saved words with flashcards
8. Show basic progress
9. Use a clean light Streamlit UI
10. Store all data in Supabase
```

This is enough for a personal IELTS Reading learning app.

Do not build payment, admin dashboard, complex auth, social features, or microservices in MVP.
