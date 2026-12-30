# Tong hop kien truc source code

Tai lieu nay tong hop lai kien truc, stack ky thuat, luong xu ly va cac quy uoc hien tai cua ung dung IELTS Reading Coach. Noi dung duoc tong hop tu source trong `backend/src`, `frontend`, `supabase` va cac file cau hinh lien quan.

Cap nhat lan cuoi: 2026-05-28

## 1. Muc tieu ung dung

IELTS Reading Coach la workspace ca nhan de:

- Tim va import bai bao theo chu de IELTS.
- Doc bai voi giao dien tap trung, highlight tu vung kho theo loai tu.
- Dung AI de trich xuat tu vung B1-C2, meaning theo context, paraphrases, collocations ngan va cau goc.
- Luu tu vao kho vocabulary rieng.
- Tra tu dien Anh-Anh va cache ket qua.
- On tap bang flashcards/SRS.
- Xuat bai doc va danh sach tu vung ra PDF; Google Drive export da co code nhung dang cho xac nhan quyen folder.

Ung dung duoc thiet ke theo mo hinh:

```mermaid
flowchart LR
  U["User"] --> FE["Streamlit frontend"]
  FE --> API["FastAPI backend /api"]
  API --> SB["Supabase Postgres"]
  API --> DICT["dictionaryapi.dev"]
  API --> AI["Groq / OpenRouter / Gemini / Cohere / Hugging Face"]
  API --> GDRIVE["Google Drive API"]
```

Nguyen tac quan trong: frontend chi goi FastAPI. Tat ca secret nhu Supabase service role key, AI API key va Google credential chi nam o backend `.env`.

## 2. Stack ky thuat

Backend:

- `FastAPI`: HTTP API.
- `Pydantic` va `pydantic-settings`: schema request/response va doc `.env`.
- `Supabase Python client`: truy cap database bang service role key.
- `httpx`: goi RSS, URL bai bao, dictionary API, Gemini/OpenRouter/Cohere/Hugging Face.
- `groq`: Groq SDK cho chat completions.
- `reportlab`: tao PDF bai doc.
- `google-api-python-client` va `google-auth`: upload PDF len Google Drive.
- `truststore`: cai dat platform trust store cho TLS tren Windows.

Frontend:

- `Streamlit`: UI nhieu page.
- `httpx`: frontend API client goi FastAPI.
- `pandas`: export CSV vocabulary.
- HTML/CSS inline trong Streamlit cho giao dien LinguistNews.
- `frontend-next/`: scaffold Next.js App Router cho migration frontend, hien chua phai UI chinh.

Database:

- Supabase Postgres.
- SQL schema trong `supabase/schema.sql`.
- Seed user mac dinh trong `supabase/seed.sql`.
- MVP dung `SUPABASE_SERVICE_ROLE_KEY` o backend, chua bat RLS cho user auth.

## 3. Cau truc thu muc chinh

```text
backend/src/app/
  main.py                  FastAPI app, CORS, health, include routers
  core/
    config.py              .env settings va provider config
    constants.py           constants provider, job type, status
    errors.py              AppError, HTTP helpers
    ssl.py                 truststore setup
  api/
    deps.py                DI dependencies, repo factory, error mapping
    routes_articles.py     article/import/discover/analyze/export endpoints
    routes_ai.py           AI tools endpoints
    routes_dictionary.py   dictionary lookup endpoint
    routes_vocabulary.py   saved vocabulary CRUD
    routes_reviews.py      SRS review endpoints
    routes_progress.py     dashboard/progress summary
  db/
    supabase_client.py     cached Supabase service client
    repositories/          Supabase table access layer
  models/                  Pydantic DTOs
  services/                Business logic
  utils/                   Extraction, JSON, text, time helpers
  prompts/                 Prompt templates
  agents/                  Placeholder cho future agents

frontend/
  streamlit_app.py         Dashboard home
  pages/
    1_Read.py              Discover, Library, Import, Reader
    2_Vocabulary.py        Dictionary va Saved Vocabulary
    3_Review.py            Flashcards/SRS UI
    4_AI_Tools.py          Sentence/examples/paraphrase/simplify tools
    5_Settings.py          API URL settings
  ui/
    api_client.py          HTTP client toi FastAPI
    components.py          Shared UI/render helpers
    constants.py           IELTS topics
    state.py               Session state defaults

supabase/
  schema.sql               Tables, indexes, triggers
  seed.sql                 Default app profile
  policies.sql             Notes ve service role/RLS
```

## 4. Backend architecture

Backend co 4 tang ro rang:

```mermaid
flowchart TB
  R["API routers"] --> S["Services"]
  S --> Repo["Repositories"]
  Repo --> DB["Supabase"]
  S --> Ext["External APIs"]
  M["Pydantic models"] --> R
  M --> S
```

### 4.1 Entry point

File: `backend/src/app/main.py`

- Tao `FastAPI(title=settings.app_name)`.
- Cai CORS tu `BACKEND_CORS_ORIGINS`.
- Cai health endpoint: `GET /api/health`.
- Include routers:
  - `/api/articles`
  - `/api/dictionary`
  - `/api/vocabulary`
  - `/api/reviews`
  - `/api/ai`
  - `/api/progress`

### 4.2 Config

File: `backend/src/app/core/config.py`

`Settings` doc tu `.env`, gom cac nhom:

- App: `APP_ENV`, `APP_NAME`, `API_PREFIX`, `BACKEND_CORS_ORIGINS`.
- Supabase: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_DEFAULT_USER_ID`.
- AI:
  - Groq: `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_TEMPERATURE`, `GROQ_MAX_TOKENS`.
  - Gemini: `GEMINI_API_KEY`, `GEMINI_MODEL`.
  - OpenRouter: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`.
  - Cohere: `COHERE_API_KEY`, `COHERE_MODEL`.
  - Hugging Face: `HUGGING_FACE_API_KEY`, `HUGGING_FACE_MODEL`.
- Dictionary: `DICTIONARY_PROVIDER`, `DICTIONARY_API_BASE_URL`.
- Google Drive: `GOOGLE_DRIVE_FOLDER_ID`, `GOOGLE_SERVICE_ACCOUNT_FILE`, `GOOGLE_SERVICE_ACCOUNT_JSON`.

Moi provider co property `*_is_configured` de tranh goi API khi key chua co.

### 4.3 Dependency injection va loi

File: `backend/src/app/api/deps.py`

- `get_client()` lay Supabase service client.
- Factory tao repositories: articles, dictionary, vocabulary, reviews, AI jobs.
- `to_http_error()` map:
  - `NotConfiguredError` thanh HTTP 503.
  - `AppError` thanh HTTP 400.
  - Loi khac thanh HTTP 500.

## 5. Database va repositories

### 5.1 Bang chinh

Tu `supabase/schema.sql`:

- `app_profiles`: profile hoc vien, target band, daily goals.
- `articles`: bai doc da import/manual save.
- `article_paragraphs`: paragraph tach tu bai doc.
- `dictionary_entries`: tu dien normalized.
- `dictionary_senses`: cac nghia/vi du/synonyms/antonyms.
- `dictionary_cache`: cache response raw tu dictionary provider.
- `ai_analysis_jobs`: trang thai job AI phan tich bai.
- `article_vocabulary_candidates`: tu vung AI goi y cho tung bai.
- `user_vocabulary`: tu da luu vao deck ca nhan.
- `vocabulary_reviews`: lich su SRS review.
- `user_article_progress`: tien do doc bai, hien tai chua dung nhieu trong UI.
- `app_settings`, `agent_sessions`, `agent_messages`: du phong settings va future agents.

### 5.2 Repository layer

Repositories nam trong `backend/src/app/db/repositories`.

| Repository | Table chinh | Vai tro |
|---|---|---|
| `ArticlesRepository` | `articles`, `article_paragraphs`, `app_profiles` | Tao/list/get/update/delete article, insert paragraphs |
| `AIJobsRepository` | `ai_analysis_jobs`, `article_vocabulary_candidates` | Tao/update job, cache completed job, replace/list candidates, xoa du lieu theo article |
| `DictionaryRepository` | `dictionary_cache`, `dictionary_entries`, `dictionary_senses` | Cache lookup raw, upsert dictionary entry/senses |
| `VocabularyRepository` | `user_vocabulary` | Save/list/get/update/delete saved vocabulary |
| `ReviewsRepository` | `vocabulary_reviews` | Lay latest reviews, tao review moi |

Repository chi lam CRUD/truy van. Logic nghiep vu nam o services.

## 6. Article workflows

### 6.1 Manual article create

Endpoint: `POST /api/articles`

Flow:

```mermaid
sequenceDiagram
  participant FE as Streamlit
  participant API as FastAPI
  participant S as ArticleService
  participant R as ArticlesRepository
  participant DB as Supabase

  FE->>API: POST /articles {title, content, topic}
  API->>S: create_article()
  S->>S: count_words, reading_time, split_paragraphs
  S->>R: ensure_profile + create article
  R->>DB: insert articles + article_paragraphs
  DB-->>FE: ArticleRead
```

### 6.2 Import from URL

Endpoint: `POST /api/articles/import-url`

File xu ly: `ArticleService.import_from_url()` va `utils/article_extraction.py`.

Quy trinh:

1. Backend fetch URL bang `httpx.AsyncClient`, timeout 20s, follow redirects.
2. HTML duoc dua vao `extract_article_from_html`.
3. Extractor uu tien JSON-LD `Article`, `NewsArticle`, `Reportage`, `BlogPosting` neu co `articleBody`.
4. Neu khong co JSON-LD tot, parser lay title/meta/h1 va cac paragraph trong `article/main`.
5. Dedupe paragraph, lay title, source host.
6. Neu content duoi 80 tu thi bao loi de nguoi dung dung URL khac hoac paste manual.
7. Tao article va paragraphs trong Supabase.

### 6.3 Discover articles

Endpoint: `GET /api/articles/discover?topic=&limit=&from_date=&to_date=`

File: `ArticleDiscoveryService`

- Dung RSS/Atom feeds theo topic.
- Nguon core: BBC, The Guardian.
- Nguon premium/bo sung: The Economist, New Scientist, Scientific American, National Geographic, The Conversation, MIT Technology Review.
- Parse RSS/Atom bang `xml.etree.ElementTree`.
- Clean HTML trong summary.
- Dedupe theo URL.
- Loc date range.
- Sort theo published date moi nhat.

Frontend `Read` cho phep:

- Chon topic.
- Chon source network.
- Chon ngay `From/To`.
- Bat/tat analyze sau import.
- Load more 5 bai/lua.

### 6.4 Library va Reader

Frontend file: `frontend/pages/1_Read.py`.

Library:

- Goi `GET /articles`.
- Cache bang `st.cache_data(ttl=90)`.
- Loc theo search, type/topic, source.
- Pagination 5 bai/trang.
- Moi card co Open va Delete.
- Candidate count lay tu `GET /articles/{id}/vocabulary-candidates`.

Reader:

- Goi `GET /articles/{id}` va candidates.
- Render article thanh sections qua `build_reader_sections`.
- Tao subheading heuristic theo keyword.
- Tao pull quote tu cau quote hoac cau dai co tu khoa.
- Highlight vocabulary bang `make_article_highlighter`.
- Mau highlight theo POS/item type:
  - noun: xanh duong.
  - verb/phrasal verb: xanh la.
  - adjective/participle/descriptive: vang.
  - adverb: tim.
  - phrase/collocation/signpost: hong.
  - fallback: xam.
- Co toolbar A-/A+, Light/Sepia/Dark, Focus.
- Co sticky ToC va Vocabulary At A Glance.
- Co Analyze, Delete, Export PDF, To Drive.

Vocabulary card trong Reader:

- Compact-first: hien word, POS/topic, Save/Known, Priority, meaning theo context, cau trong bai va `IELTS paraphrases`.
- `Show more` moi hien collocations, example neu da co san, va reason.
- POS pill dung mau khac nhau giua noun/verb/adjective/adverb/phrase de dong nhat voi highlight trong bai doc.
- Save goi `POST /api/vocabulary/save`; Known hien o UI nhung chua co interaction tracking rieng theo candidate.

## 7. AI architecture

### 7.1 Provider abstraction

File: `backend/src/app/services/ai_provider_service.py`

`AIProviderService` gom 5 provider:

- Groq
- OpenRouter
- Gemini
- Cohere
- Hugging Face Router

Public API chinh:

```python
await AIProviderService(provider, model).complete_json(system_prompt, user_prompt, max_tokens=None)
```

Tat ca provider tra ve JSON object da qua `coerce_json_object`.

Xu ly rieng tung provider:

- Groq:
  - Dung `AsyncGroq`.
  - Json mode chi bat voi model co ho tro.
  - Retry 3 lan voi transient status.
- OpenRouter:
  - Goi OpenAI-compatible endpoint.
  - Retry timeout/429/5xx.
  - Json mode tat voi model `:free`.
  - Loi `choices`/response format duoc normalize bang `extract_openai_compatible_content`.
- Gemini:
  - Goi `generateContent`.
  - Dung `responseMimeType: application/json`.
- Cohere:
  - Goi `/v2/chat`.
  - Dung `response_format: json_object`.
- Hugging Face:
  - Goi OpenAI-compatible router.
  - Tat json mode voi model reasoning/thinking khong on dinh.

`GET /api/ai/models` tra ve provider nao da configure va danh sach model options de frontend render selectbox.

### 7.2 Article vocabulary analysis

File: `backend/src/app/services/vocabulary_analyzer_service.py`

Endpoint: `POST /api/articles/{article_id}/analyze`

Flow:

```mermaid
flowchart TD
  A["User click Analyze"] --> B["routes_articles.analyze_article"]
  B --> C["VocabularyAnalyzerService.schedule"]
  C --> D{"Completed cache exists?"}
  D -->|Yes| E["Return cached job"]
  D -->|No| F["Create pending ai_analysis_jobs"]
  F --> G["FastAPI BackgroundTasks run_job"]
  G --> H["Fetch article content"]
  H --> I["Run provider analysis"]
  I --> J{"Low quality?"}
  J -->|Yes| K["Quality retry"]
  K --> L{"Still low quality?"}
  J -->|No| M["Normalize candidates"]
  L -->|Yes| N["Fallback provider"]
  L -->|No| M
  N --> M
  M --> O["replace article_vocabulary_candidates"]
  O --> P["Update article level/band"]
  P --> Q["Mark job completed"]
```

Cache job:

- Neu `force=False`, service tim `latest_completed` theo:
  - `article_id`
  - `job_type = vocabulary_extraction`
  - provider
  - model
  - prompt_version
- Neu co thi tra ve completed job thay vi goi AI.
- `DEFAULT_PROMPT_VERSION` hien la `v3`, sau khi toi uu compact card/token. Version nay tranh dung lai cache tu prompt cu.

Quality guard:

- Muc tieu toi thieu:
  - Duoi 300 tu: 8 candidates.
  - 300-900 tu: 15 candidates.
  - Tren 900 tu: 25 candidates.
- Voi bai tren 300 tu, can co lexical spread:
  - It nhat 2 verbs/phrasal verbs.
  - It nhat 2 adjectives/adverbs/participles/descriptive words.
- Neu sparse hoac noun-only thi quality retry.

Token/card optimization hien tai:

- Rich prompt `vocabulary_extraction_prompt.md` yeu cau compact JSON only.
- `simple_explanation` la meaning theo context, toi da 22 words.
- `original_sentence` la excerpt tu bai, toi da 25 words.
- `paraphrases` toi da 3 IELTS equivalents.
- `collocations` toi da 2 short items.
- Khong yeu cau AI sinh `example_sentences` trong extraction step; examples nen sinh on demand qua AI tools khi can.
- Backend co post-processing `compact_candidate()` de clamp field sau khi AI tra ve, phong truong hop model khong nghe prompt.
- Chua trien khai pipeline 2 buoc `AI candidate selection -> dictionary enrichment -> AI context selector`; do la huong toi uu lon hon cho phase sau.

### 7.3 Chunking va budget analysis

Do mot so provider loi voi input/output dai, code co 2 chien luoc:

1. Rich analysis:
   - Dung prompt day du `vocabulary_extraction_prompt.md`.
   - Ap dung chu yeu voi Groq rich model `llama-3.3-70b-versatile`.

2. Budget analysis:
   - Dung cho OpenRouter, Gemini, Cohere, Hugging Face va Groq model khong nam trong rich set.
   - Chunk article theo paragraph:
     - target 3000 chars.
     - max 4200 chars.
    - Moi chunk yeu cau JSON minified voi key ngan (`w`, `l`, `pos`, `lvl`, `type`, `p`, `def`, `sent`, `col`, `para`).
   - `BUDGET_MAX_TOKENS = 2400`.
   - Neu parse/validation loi, fallback sang terms-only JSON.
   - Neu timeout transient, chunk duoc tach nho tiep toi nguong toi thieu.

Merge chunk:

- Dedupe theo lemma/word lowercased.
- Sort theo `priority_score`.
- Gioi han max candidates:
  - Duoi 300 tu: 15.
  - 300-900 tu: 30.
  - Tren 900 tu: 45.

### 7.4 AI Tools

File: `routes_ai.py`, frontend `pages/4_AI_Tools.py`.

Cac endpoint:

- `POST /api/ai/explain-sentence`
- `POST /api/ai/generate-examples`
- `POST /api/ai/paraphrases`
- `POST /api/ai/simplify-paragraph`
- `GET /api/ai/models`

Prompt templates nam trong `backend/src/app/prompts`.

## 8. Dictionary va vocabulary

### 8.1 Dictionary lookup

Endpoint: `GET /api/dictionary/lookup?word=...`

File: `DictionaryService`

Flow:

1. Lowercase query.
2. Check `dictionary_cache` theo provider/query.
3. Neu co cache, normalize cached raw JSON.
4. Neu chua co, goi `dictionaryapi.dev`.
5. Save raw response vao `dictionary_cache`.
6. Normalize:
   - lemma
   - part_of_speech
   - phonetic/audio
   - toi da 5 definitions
   - examples/synonyms/antonyms
7. Upsert `dictionary_entries` va insert `dictionary_senses` neu chua co.

Frontend Dictionary:

- Search centered.
- `Word of the Day` lay tu saved vocab moi nhat neu co, fallback word mau.
- Recent searches luu trong `st.session_state.dictionary_recent`.
- Nut Add to Flashcards goi `POST /vocabulary/save`.
- Saved Vocabulary co filter search/status/difficulty/topic, update/delete va export CSV.

### 8.2 Saved vocabulary

Endpoints:

- `POST /api/vocabulary/save`
- `GET /api/vocabulary`
- `PATCH /api/vocabulary/{vocab_id}`
- `DELETE /api/vocabulary/{vocab_id}`

`VocabularyRepository.save` upsert theo unique `(user_id, word_or_phrase)`, nen save trung tu se update/giu mot row thay vi nhan ban.

Status hop le:

- `new`
- `learning`
- `mastered`

## 9. Review va SRS

Endpoints:

- `GET /api/reviews/today`
- `POST /api/reviews/{user_vocabulary_id}/answer`

Files:

- `ReviewService`
- `srs_service.py`

`due_today()`:

- Lay tat ca saved vocabulary cua default user.
- Lay review history theo vocab ids.
- Chon latest review moi nhat moi tu.
- Neu chua co review thi due ngay.
- Neu `next_review_at <= now` thi due.

`calculate_next_review()`:

| Rating | Interval | Ease |
|---|---|---|
| again | 1 day | ease - 0.2, min 1.3 |
| hard | previous * 1.2 | ease - 0.1, min 1.3 |
| good | previous * ease | unchanged |
| easy | previous * (ease + 0.3), min 4 | ease + 0.15 |

Sau khi answer, vocab status duoc update thanh `learning`.

Frontend Flashcards:

- Lay queue tu `/reviews/today`.
- Lay stats tu `/progress/summary`.
- Render card lon, show answer, 4 nut rating.
- Stats hien current streak synthetic, mastered words, due today.

## 10. PDF va Google Drive export

Endpoint:

- `GET /api/articles/{article_id}/export.pdf`
- `POST /api/articles/{article_id}/export/google-drive`

File: `ArticleExportService`

PDF:

- Dung ReportLab.
- Lay article + candidates.
- Render title, metadata, article paragraphs.
- Highlight vocabulary trong bai doc theo POS/item type, cung palette voi web:
  - noun: `#DBEAFE / #1E3A8A`
  - verb: `#DCFCE7 / #166534`
  - adjective: `#FEF3C7 / #92400E`
  - adverb: `#F3E8FF / #6B21A8`
  - phrase: `#FFE4E6 / #9F1239`
  - fallback: `#E2E8F0 / #334155`
- Sau page break, render `Vocabulary to Learn`.
- Moi candidate la card de tranh bang bi tran.
- Card co word, priority, POS color pill, topic text, meaning, original sentence, collocations, paraphrases va example neu du lieu cu co san.
- PDF van render expanded-ish card hon web compact view, nhung dung cung POS palette va card layout de tranh bang bi tran.

Google Drive:

- Build PDF truoc.
- Dung service account credentials tu file path hoac JSON env.
- Upload vao folder configured voi `supportsAllDrives=True`.
- Scope dang dung: `https://www.googleapis.com/auth/drive`.
- Can share Drive folder cho service account email.
- Trang thai ngay 2026-05-28: code doc duoc credential va goi duoc Google Drive API, nhung upload dang bi `insufficientParentPermissions` voi folder hien tai. Tinh nang tam de do cho toi khi quyen folder duoc user xac minh lai.

## 11. Frontend architecture

### 11.1 API client

File: `frontend/ui/api_client.py`

- `DEFAULT_API_BASE_URL = http://localhost:8000/api`.
- Tat ca page dung `APIClient`.
- `_request` gom error handling:
  - RequestError: cannot connect.
  - HTTP >= 400: lay `detail` JSON neu co.
  - HTTP 204: return `None`.
- PDF download dung method rieng `export_article_pdf` vi response la bytes.

Trang thai UI hien tai:

- UI chinh dang chay la Streamlit tai `http://127.0.0.1:8501`.
- Next.js scaffold o `frontend-next/` co API client TypeScript va lint config, dung cho phase migration tiep theo.
- Chua chuyen cac luong Read/Dictionary/Review sang Next.

### 11.2 State va cache

File: `frontend/ui/state.py`

Session keys:

- `selected_article_id`
- `api_base_url`
- `show_review_back`
- `article_library_page`
- `read_view`
- `custom_models_by_provider`
- `discover_visible_count`
- `reader_font_scale`
- `reader_color_mode`
- `reader_focus_mode`

Trong `1_Read.py`, cac API read-heavy duoc cache bang `st.cache_data`:

- AI models: 120s.
- Articles: 90s.
- Candidates: 120s.
- Discovered articles: 240s.
- Article detail: 120s.

`clear_cached_read_data()` goi `st.cache_data.clear()` sau import/delete/analyze/save can refresh.

### 11.3 Read page

File: `frontend/pages/1_Read.py`

Views:

- `discover`
- `library`
- `url`
- `manual`
- `reader`

Routing bang `st.query_params["view"]` va `article_id`.

Model preferences:

- Luu vao `frontend/model_preferences.json`.
- Ghi nho custom models theo provider va last selected model.

### 11.4 Vocabulary page

File: `frontend/pages/2_Vocabulary.py`

Chuc nang:

- Dictionary search.
- Recent searches in session.
- Word card.
- Add to flashcards.
- Manual save trong expander.
- Saved Vocabulary list voi filter, status update, delete, export CSV.

### 11.5 Review page

File: `frontend/pages/3_Review.py`

Chuc nang:

- Lay due queue.
- Card mat truoc/mat sau.
- Submit rating SRS.
- Learning stats.

### 11.6 AI Tools va Settings

Files:

- `frontend/pages/4_AI_Tools.py`: tab UI goi 4 AI endpoints.
- `frontend/pages/5_Settings.py`: thay doi API base URL trong session.

## 12. Cac luong xu ly chinh

### 12.1 Import va analyze tu Find Articles

```mermaid
sequenceDiagram
  participant FE as Read Discover
  participant API as FastAPI
  participant RSS as RSS feeds
  participant DB as Supabase
  participant AI as AI provider

  FE->>API: GET /articles/discover
  API->>RSS: fetch RSS/Atom feeds
  RSS-->>API: feed XML
  API-->>FE: discovered articles
  FE->>API: POST /articles/import-url
  API->>API: fetch URL + extract text
  API->>DB: insert article
  API-->>FE: ArticleRead
  opt Analyze enabled
    FE->>API: POST /articles/{id}/analyze
    API->>DB: create ai_analysis_jobs pending
    API-->>FE: job id
    API->>AI: chunked/normal JSON completion
    AI-->>API: JSON vocabulary
    API->>DB: replace candidates + complete job
    FE->>API: poll /articles/jobs/{job_id}
  end
```

### 12.2 Save vocabulary tu Reader

```mermaid
flowchart LR
  A["AI candidate card"] --> B["Save button"]
  B --> C["POST /api/vocabulary/save"]
  C --> D["upsert user_vocabulary by user_id + word_or_phrase"]
  D --> E["Available in Dictionary and Flashcards"]
```

### 12.3 Review flashcard

```mermaid
flowchart LR
  A["GET /reviews/today"] --> B["Show first due card"]
  B --> C["Show answer"]
  C --> D["again/hard/good/easy"]
  D --> E["POST /reviews/{id}/answer"]
  E --> F["calculate_next_review"]
  F --> G["insert vocabulary_reviews"]
  G --> H["update user_vocabulary.status = learning"]
```

## 13. Prompt va JSON handling

Prompt files:

- `vocabulary_extraction_prompt.md`
- `sentence_explanation_prompt.md`
- `example_generation_prompt.md`
- `paraphrase_prompt.md`
- `simplify_paragraph_prompt.md`

JSON handling:

- `utils/json_utils.py` co `coerce_json_object`.
- Neu model tra ve fenced markdown, parser cat fence.
- Neu response co text thua, parser lay substring tu `{` dau den `}` cuoi.
- Voi vocabulary analysis, Pydantic `ArticleAnalysisResult` va `VocabularyCandidate` validate output.
- Budget prompts dung minified JSON de giam token output.
- Prompt vocabulary version hien tai: `v3`.
- Sau validation, `compact_candidate()` gioi han:
  - meaning/context explanation: 22 words.
  - original sentence: 25 words.
  - paraphrases: 3 items.
  - collocations: 2 items.
  - examples: 1 item neu co du lieu cu/fallback.
- Dinh huong moi: AI khong dong vai tu dien day du; dictionary API/cache se lay du lieu nen, AI chi nen chon item va tinh chinh theo context. Phan dictionary-backed enrichment chua duoc noi vao extraction pipeline.

## 14. Quy uoc mau POS

Dung trong web Reader, vocab detail va PDF:

| Loai | Dieu kien | Class/PDF bucket | Mau |
|---|---|---|---|
| noun | `noun` trong POS/type | `pos-noun` | xanh duong |
| verb | `verb` hoac `phrasal` | `pos-verb` | xanh la |
| adjective | `adjective`, `participle`, `descriptive` | `pos-adjective` | vang |
| adverb | `adverb` | `pos-adverb` | tim |
| phrase | `phrase`, `collocation`, `signpost` | `pos-phrase` | hong |
| fallback | khong match | `pos-word` | xam |

Logic web nam o `frontend/ui/components.py::candidate_pos_class`.
Logic PDF nam o `backend/src/app/services/export_service.py::candidate_pos_bucket`.

## 15. Bao mat va cau hinh

- Supabase service role key chi dung trong backend.
- Streamlit khong doc hay expose service role key.
- `.env` chua:
  - Supabase keys.
  - AI provider keys.
  - Google Drive credentials.
- `.env.example` la mau config.
- `policies.sql` ghi chu MVP personal mode dung service role, chua RLS.

## 16. Testing va quality gates

Thu muc tests nam o `backend/tests`.

Da co tests cho:

- AI provider service.
- API smoke.
- Article discovery.
- Article extraction.
- Article service.
- Dictionary service.
- SRS service.
- Text processing.
- Vocabulary analyzer service.

Lenh thuong dung:

```powershell
py -m pytest backend/tests
py -m ruff check . --no-cache
```

Neu `compileall` bi loi `PermissionError` voi `__pycache__` tren Windows, co the kiem tra syntax bang:

```powershell
py -c "import ast, pathlib; ast.parse(pathlib.Path('frontend/pages/2_Vocabulary.py').read_text(encoding='utf-8')); print('syntax ok')"
```

## 17. Cach chay local

Backend:

```powershell
py -m uvicorn backend.src.app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
py -m streamlit run frontend/streamlit_app.py --server.port 8501 --server.headless true
```

Health check:

```powershell
Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8000/api/health
```

## 18. Diem mo rong tiep theo

Nen can nhac cac viec sau khi app lon hon:

- Tach CSS sidebar/layout thanh module dung chung de tranh lap code giua `Read`, `Vocabulary`, `Review`.
- Them auth that su va RLS thay cho default user personal mode.
- Them confirm dialog cho Delete article/vocabulary.
- Luu reading progress vao `user_article_progress`.
- Chuyen background AI job sang queue worker rieng neu can scale.
- Luu image/hero assets local hoac qua CDN rieng de tranh phu thuoc Unsplash runtime.
- Them integration tests cho PDF export va Google Drive mock.
- Hoan thien `agents/` neu muon co AI tutor/agent theo session.
- Noi dictionary cache vao vocabulary extraction:
  - AI chi chon candidate terms.
  - Backend lookup dictionary/datamuse/cache.
  - AI context selector chon meaning/paraphrase ngan.
- Them card actions on-demand: `Explain`, `Practice`, `More examples` va cache ket qua theo candidate.
- Them bang/tracking neu can: `article_vocab_cards`, `vocab_interactions`, hoac mo rong `article_vocabulary_candidates` thay vi tao bang moi.

## 19. Source map nhanh

Neu can sua mot tinh nang, tim theo bang nay:

| Tinh nang | Backend | Frontend |
|---|---|---|
| Import URL/manual article | `article_service.py`, `routes_articles.py`, `article_extraction.py` | `pages/1_Read.py` |
| Find articles RSS | `article_discovery_service.py` | `pages/1_Read.py` |
| AI model options/provider | `ai_provider_service.py`, `config.py` | `pages/1_Read.py::model_controls` |
| Analyze vocabulary | `vocabulary_analyzer_service.py`, `models/ai.py` | `pages/1_Read.py::analyze_selected_article` |
| Reader highlight | `frontend/ui/components.py` | `pages/1_Read.py` |
| PDF export | `export_service.py` | `APIClient.export_article_pdf`, `pages/1_Read.py` |
| Google Drive export | `export_service.py` | `pages/1_Read.py` |
| Dictionary lookup | `dictionary_service.py`, `dictionary_repo.py` | `pages/2_Vocabulary.py` |
| Saved vocabulary | `routes_vocabulary.py`, `vocabulary_repo.py` | `pages/2_Vocabulary.py`, `components.render_candidate` |
| Flashcards/SRS | `review_service.py`, `srs_service.py`, `reviews_repo.py` | `pages/3_Review.py` |
| Progress summary | `routes_progress.py` | `streamlit_app.py`, `pages/3_Review.py` |
| AI tools | `routes_ai.py`, `prompts/` | `pages/4_AI_Tools.py` |
