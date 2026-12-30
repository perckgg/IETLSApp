# Frontend Migration Guide

Guide này mô tả hướng chuyển frontend IELTS Reading App từ Streamlit sang giao diện web hiện đại hơn, trong khi vẫn giữ FastAPI backend hiện tại.

## 1. Mục tiêu

- Thay Streamlit bằng frontend mượt hơn, responsive hơn và dễ tùy biến UI.
- Giữ FastAPI là backend chính, tiếp tục quản lý Supabase, AI providers, dictionary, PDF export và secrets.
- Frontend mới chỉ gọi REST API qua `http://localhost:8000/api`.
- Migrate từng phần, không xoá Streamlit cho đến khi frontend mới đủ tính năng.

## 2. Stack khuyến nghị

Nên dùng:

- **Next.js**: routing, layout, deployment và mở rộng tốt.
- **TypeScript**: type safety cho API response/request.
- **Tailwind CSS**: styling nhanh, nhất quán, responsive.
- **shadcn/ui**: component đẹp, dễ chỉnh, không bị khóa vào design system cứng.
- **TanStack Query**: quản lý API fetching, cache, loading, refetch và error state.
- **React Hook Form + Zod**: form import article, vocabulary, AI tools, settings.

Không nên tiếp tục mở rộng Streamlit nếu mục tiêu là UI mượt, vì app hiện có nhiều trạng thái tương tác như reader, flashcard, filter, import, analyze job và vocabulary management.

## 3. Kiến trúc mục tiêu

```text
frontend/
  next-app/
    app/
      layout.tsx
      page.tsx
      read/
        page.tsx
        [articleId]/
          page.tsx
      vocabulary/
        page.tsx
      review/
        page.tsx
      ai-tools/
        page.tsx
      settings/
        page.tsx
    components/
      app-sidebar.tsx
      top-nav.tsx
      metric-card.tsx
      article-card.tsx
      reader-view.tsx
      vocabulary-candidate-card.tsx
      flashcard.tsx
      api-error.tsx
    lib/
      api.ts
      types.ts
      constants.ts
      highlight.ts
    hooks/
      use-api-base-url.ts
      use-article-job.ts
```

## 4. Mapping từ Streamlit sang Next.js

| Streamlit hiện tại | Next.js mục tiêu |
|---|---|
| `frontend\streamlit_app.py` | `app\page.tsx` |
| `frontend\pages\1_Read.py` | `app\read\page.tsx`, `app\read\[articleId]\page.tsx` |
| `frontend\pages\2_Vocabulary.py` | `app\vocabulary\page.tsx` |
| `frontend\pages\3_Review.py` | `app\review\page.tsx` |
| `frontend\pages\4_AI_Tools.py` | `app\ai-tools\page.tsx` |
| `frontend\pages\5_Settings.py` | `app\settings\page.tsx` |
| `frontend\ui\api_client.py` | `lib\api.ts` |
| `frontend\ui\constants.py` | `lib\constants.ts` |
| `frontend\ui\components.py` | `components\*`, `lib\highlight.ts` |
| `st.session_state` | URL params, local state, Zustand hoặc localStorage |
| `st.cache_data` | TanStack Query cache |
| `st.rerun()` | Query invalidation hoặc router navigation |

## 5. API client TypeScript

Port toàn bộ method từ `frontend\ui\api_client.py` sang `lib\api.ts`.

Các endpoint chính:

```text
GET    /health
GET    /progress/summary
GET    /ai/models
POST   /articles
POST   /articles/import-url
GET    /articles/discover
GET    /articles
GET    /articles/{article_id}
DELETE /articles/{article_id}
POST   /articles/{article_id}/analyze
GET    /articles/jobs/{job_id}
GET    /articles/{article_id}/vocabulary-candidates
GET    /articles/{article_id}/export.pdf
POST   /articles/{article_id}/export/google-drive
GET    /dictionary/lookup
POST   /vocabulary/save
GET    /vocabulary
PATCH  /vocabulary/{vocab_id}
DELETE /vocabulary/{vocab_id}
GET    /reviews/today
POST   /reviews/{user_vocabulary_id}/answer
POST   /ai/explain-sentence
POST   /ai/generate-examples
POST   /ai/paraphrases
POST   /ai/simplify-paragraph
```

Ví dụ cấu trúc `lib\api.ts`:

```ts
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}
```

## 6. TypeScript types

Nên tạo `lib\types.ts` tương ứng với Pydantic models:

- `ArticleRead`
- `ArticleListItem`
- `DiscoveredArticle`
- `VocabularyRead`
- `VocabularyCandidate`
- `AnalyzeArticleResponse`
- `AIJobRead`
- `ProgressSummary`
- `ReviewQueueItem`

Có thể viết thủ công trước để migrate nhanh. Sau này có thể generate từ OpenAPI schema của FastAPI.

## 7. Các màn hình cần migrate

### 7.1 Dashboard

Nguồn hiện tại: `frontend\streamlit_app.py`

Tính năng:

- Health check backend.
- Progress metrics: articles, saved words, due today, mastered.
- Topic chart.
- Recent articles.

Ưu tiên: migrate đầu tiên vì đơn giản, dùng để kiểm tra API client và layout.

### 7.2 Read

Nguồn hiện tại: `frontend\pages\1_Read.py`

Tách thành:

- `app\read\page.tsx`: Discover, Library, Import URL, Paste Manually.
- `app\read\[articleId]\page.tsx`: Reader detail.

Tính năng cần giữ:

- Discover articles theo topic/date/source.
- Import discovered article.
- Import URL.
- Paste article manually.
- Library search/filter/pagination.
- Reader hiển thị article và highlight vocabulary candidates.
- Analyze article bằng provider/model.
- Poll AI job status.
- Save vocabulary candidate.
- Delete article.
- Export PDF.
- Upload PDF to Google Drive.

Điểm cần cải thiện:

- Không hardcode URL như `http://127.0.0.1:8501`.
- Trạng thái selected article nên nằm trong route `/read/{articleId}` thay vì session state.
- AI analyze nên dùng hook polling thay cho `time.sleep`.
- Highlight nên dùng function riêng trong `lib\highlight.ts`.

### 7.3 Vocabulary

Nguồn hiện tại: `frontend\pages\2_Vocabulary.py`

Tính năng cần giữ:

- Dictionary lookup.
- Save vocabulary manually.
- Search/filter vocabulary.
- Update status/note.
- Delete vocabulary.
- Export CSV.

Điểm cần cải thiện:

- Dùng table/card responsive.
- Dùng optimistic update hoặc invalidate query sau khi update/delete.
- Dùng form validation với Zod.

### 7.4 Review

Nguồn hiện tại: `frontend\pages\3_Review.py`

Tính năng cần giữ:

- Load due review queue.
- Hiển thị flashcard.
- Show answer.
- Rating: again, hard, good, easy.

Điểm cần cải thiện:

- Flashcard animation.
- Keyboard shortcuts: `1`, `2`, `3`, `4`, `Space`.
- Sau khi answer thì tự chuyển sang card tiếp theo.

### 7.5 AI Tools

Nguồn hiện tại: `frontend\pages\4_AI_Tools.py`

Tính năng cần giữ:

- Explain sentence.
- Generate examples.
- Generate paraphrases.
- Simplify paragraph.

Điểm cần cải thiện:

- Output render thành card/section thay vì raw JSON.
- Có copy button.
- Có loading state riêng từng tab.

### 7.6 Settings

Nguồn hiện tại: `frontend\pages\5_Settings.py`

Tính năng cần giữ:

- API base URL.
- Target band.
- Provider/model info.

Điểm cần cải thiện:

- API base URL nên lấy từ `.env.local` cho mặc định.
- Nếu cho user chỉnh API URL runtime, lưu vào localStorage.

## 8. State management

Ưu tiên dùng:

- URL route cho page state lớn: article detail, read tab/view.
- URL query params cho filters: topic, source, date, search.
- TanStack Query cho server state.
- React local state cho UI state nhỏ: dialog open, flashcard answer visible.
- localStorage cho settings cá nhân như API base URL nếu cần.

Chỉ dùng Zustand nếu state bắt đầu phức tạp. Giai đoạn đầu chưa cần.

## 9. Data fetching và cache

Thay `st.cache_data` bằng TanStack Query:

```ts
useQuery({
  queryKey: ["articles"],
  queryFn: api.listArticles,
});
```

Sau mutation:

```ts
queryClient.invalidateQueries({ queryKey: ["articles"] });
queryClient.invalidateQueries({ queryKey: ["progress-summary"] });
```

Polling AI job:

```ts
useQuery({
  queryKey: ["article-job", jobId],
  queryFn: () => api.getJob(jobId),
  enabled: Boolean(jobId),
  refetchInterval: (query) =>
    query.state.data?.status === "pending" ? 2000 : false,
});
```

## 10. Styling guideline

Nên giữ visual direction hiện tại nhưng làm sạch implementation:

- Sidebar cố định cho desktop, bottom nav hoặc drawer cho mobile.
- Reader width tối đa khoảng `880px - 980px`.
- Font size article khoảng `18px`, line-height `1.75`.
- Highlight vocabulary bằng background vàng nhạt.
- Card style thống nhất: border, rounded, subtle shadow.
- Không dùng raw HTML trừ phần render article highlight đã sanitize kỹ.

## 11. Bảo mật

- Không đưa `SUPABASE_SERVICE_ROLE_KEY`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` vào frontend.
- Frontend chỉ dùng `NEXT_PUBLIC_API_BASE_URL`.
- Backend vẫn là nơi gọi Supabase service role và AI providers.
- Nếu sau này public app cho nhiều user, cần bổ sung auth trước khi cho frontend gọi API cá nhân hóa.

## 12. CORS

Khi chạy Next.js local, frontend thường ở:

```text
http://localhost:3000
```

Backend FastAPI cần cho phép origin này qua cấu hình `backend_cors_origins`.

Ví dụ `.env`:

```env
BACKEND_CORS_ORIGINS=["http://localhost:3000"]
```

Giữ `http://localhost:8501` trong giai đoạn migrate song song nếu vẫn chạy Streamlit.

## 13. Lộ trình migrate đề xuất

### Phase 1: Bootstrap frontend mới

- Tạo Next.js app trong `frontend\next-app`.
- Cài Tailwind, shadcn/ui, TanStack Query, React Hook Form, Zod.
- Cấu hình `.env.local` với `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api`.
- Tạo layout, sidebar, API client, types, constants.

### Phase 2: Migrate màn đơn giản

- Dashboard.
- Settings.
- AI Tools.
- Review.

Mục tiêu phase này là xác nhận API client, error handling, loading state và routing hoạt động ổn.

### Phase 3: Migrate Vocabulary

- Dictionary lookup.
- Manual save.
- List/search/filter.
- Update/delete.
- Export CSV.

### Phase 4: Migrate Read

- Discover.
- Import URL.
- Paste manually.
- Library.
- Reader detail.
- Highlight candidates.
- Analyze article + polling.
- Save candidate.
- Export PDF và Google Drive.

### Phase 5: Cleanup

- So sánh feature parity với Streamlit.
- Cập nhật README run command.
- Xoá Streamlit frontend nếu không còn cần rollback.
- Gỡ dependency `streamlit` và `pandas` nếu pandas chỉ dùng cho CSV export ở Streamlit.

## 14. Definition of Done

Frontend mới được xem là đủ thay Streamlit khi:

- Tất cả màn hình Streamlit hiện tại có bản tương đương.
- Không còn thao tác nào bắt buộc quay lại Streamlit.
- Import article, analyze AI, save vocabulary, review flashcard và export PDF hoạt động.
- Loading/error state rõ ràng.
- Responsive tốt trên desktop và tablet.
- Secrets vẫn chỉ nằm ở backend.
- README đã cập nhật cách chạy frontend mới.

## 15. Commands tham khảo

Tạo app:

```powershell
Set-Location frontend
npx create-next-app@latest next-app --typescript --tailwind --eslint --app --src-dir false
Set-Location next-app
npm install @tanstack/react-query react-hook-form zod @hookform/resolvers lucide-react
npx shadcn@latest init
```

Chạy dev:

```powershell
Set-Location frontend\next-app
npm run dev
```

Backend vẫn chạy như hiện tại:

```powershell
uvicorn backend.src.app.main:app --reload --host 0.0.0.0 --port 8000
```
