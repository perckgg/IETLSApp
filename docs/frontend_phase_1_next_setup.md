# Frontend migration: Next.js setup and current status

This document started as the Phase 1 setup note and now tracks the current Next.js frontend state.

Current status as of 2026-05-29:

- Next.js is the active migrated UI at `http://localhost:3000`.
- Streamlit remains available at `http://127.0.0.1:8501` as rollback/reference during cleanup.
- `frontend-next/` contains migrated routes for Dashboard, Read, Vocabulary, Review, AI Tools and Settings.
- Dependencies have been installed in this workspace.
- `eslint.config.mjs` ignores `.next/**`, `node_modules/**`, `out/**`, `dist/**`, and `next-env.d.ts`.
- shadcn/ui components used so far: button, card, input, select, badge, dialog, dropdown-menu, tabs and textarea.

Backend target:

```text
http://localhost:8000/api
```

The current scaffold lives in:

```text
frontend-next/
```

## 1. Commands for a fresh setup

If starting from an empty folder, use:

```powershell
npx create-next-app@latest frontend-next --typescript --tailwind --eslint --app --src-dir --import-alias "@/*"
Set-Location frontend-next
npm install
npx shadcn@latest init
```

Recommended shadcn answers for this project:

```text
Style: New York
Base color: Slate
CSS variables: yes
Icon library: Lucide
```

Then add common shadcn components as needed:

```powershell
npx shadcn@latest add button card input select badge dialog dropdown-menu tabs textarea
```

If the shadcn CLI cannot reach `https://ui.shadcn.com` because of local certificate validation, options are:

- configure the corporate/root CA through Node,
- retry an older CLI version such as `npx shadcn@4.7.0 ...`,
- temporarily set npm `strict-ssl=false` only for local install work,
- or manually create the shadcn-style components needed for Phase 2.

## 2. Commands for this repo scaffold

This repo already has a hand-created Phase 1 scaffold under `frontend-next/`.

Install dependencies:

```powershell
Set-Location C:\Working\IELTSApp\frontend-next
npm install
```

Create local env:

```powershell
Copy-Item .env.example .env.local
```

Run Next.js:

```powershell
npm run dev
```

Open:

```text
http://localhost:3000
```

## 3. Environment variable

The API client reads:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api
```

If the variable is missing, it falls back to:

```text
http://localhost:8000/api
```

## 4. Current route map

```text
frontend-next/
  package.json
  .env.example
  next.config.ts
  tailwind.config.ts
  postcss.config.mjs
  components.json
  tsconfig.json
  eslint.config.mjs
  src/app/
    globals.css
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
  src/components/
    app-shell.tsx
    query-provider.tsx
    ui/
  src/lib/
    utils.ts
    constants.ts
    api/
      client.ts
      runtime.ts
      types.ts
```

## 5. API client design

File:

```text
frontend-next/src/lib/api/client.ts
```

Features:

- Uses standard `fetch`, no Axios dependency.
- Uses `NEXT_PUBLIC_API_BASE_URL` with fallback.
- Supports runtime API URL override from Settings via `localStorage`.
- Throws `ApiError` for HTTP 400/500 style responses.
- Reads FastAPI `detail` payloads when available.
- Returns typed responses.
- Includes article import/discover/analyze/export, dictionary, vocabulary, review, progress and AI tools endpoints.

Basic usage:

```ts
import { apiClient } from "@/lib/api/client";

const articles = await apiClient.listArticles();
const article = await apiClient.getArticle(articleId);
const candidates = await apiClient.listVocabularyCandidates(articleId);
```

## 6. TypeScript interfaces

File:

```text
frontend-next/src/lib/api/types.ts
```

Current models include:

- `Article`
- `ArticleListItem`
- `DiscoveredArticle`
- `VocabularyCandidate`
- `VocabularyRead`
- `DictionaryLookupResult`
- `AnalyzeArticleResponse`
- `AIJobRead`
- `ReviewQueueItem`
- `ProgressSummary`
- `HealthResponse`
- `ApiErrorPayload`

## 7. Verification

Run:

```powershell
Set-Location C:\Working\IELTSApp\frontend-next
npm run lint
npm run build
```

Keep Streamlit as the behavioral reference until the user explicitly confirms it can be removed.
