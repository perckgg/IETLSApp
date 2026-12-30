# IELTS Reading Coach

Personal IELTS Reading workspace built with FastAPI, Next.js, Streamlit, Supabase, multi-provider AI, and an English-English dictionary cache.

## Features

- Save and reopen IELTS reading articles in the Next.js UI.
- Import article text from a URL.
- Store articles, vocabulary, AI jobs, review history, and dictionary cache in Supabase.
- Look up English definitions through `dictionaryapi.dev`, cached in Supabase.
- Analyze articles with Groq, OpenRouter, or Gemini from the backend only.
- Save useful words and phrases into a vocabulary notebook.
- Review saved vocabulary with a simple spaced repetition flow.
- Use AI tools for sentence explanation, examples, paraphrases, and paragraph simplification.
- Export a highlighted reading PDF with the vocabulary list.

## 1. Create Supabase Project

1. Open [Supabase](https://supabase.com/) and create a new project.
2. Go to `SQL Editor`.
3. Run [supabase/schema.sql](/C:/Working/IELTSApp/supabase/schema.sql).
4. Run [supabase/seed.sql](/C:/Working/IELTSApp/supabase/seed.sql).
5. Go to `Project Settings` -> `API`.
6. Copy:
   - Project URL
   - anon public key
   - service_role key

The backend uses the service role key. Never put the service role key in Streamlit or browser code.

## 2. Configure Environment

Copy `.env.example` to `.env` and fill in the values:

```powershell
Copy-Item .env.example .env
```

Important values:

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_DEFAULT_USER_ID=00000000-0000-0000-0000-000000000000
GROQ_API_KEY=your-groq-api-key
GEMINI_API_KEY=your-gemini-api-key
OPENROUTER_API_KEY=your-openrouter-api-key
```

The default user id must match the id inserted in `supabase/seed.sql`, or you can edit both to another UUID.

## Google Drive PDF Export

PDF download works locally without Google configuration. To upload PDFs into a Google Drive folder:

1. Create a Google Cloud service account and download its JSON credential file.
2. Enable the Google Drive API for that Google Cloud project.
3. Share your target Drive folder with the service account email.
4. Add these values to `.env`:

```env
GOOGLE_DRIVE_FOLDER_ID=your-folder-id
GOOGLE_SERVICE_ACCOUNT_FILE=C:\path\to\service-account.json
```

You can alternatively put the full JSON into `GOOGLE_SERVICE_ACCOUNT_JSON`, but a local file is usually cleaner.

## 3. Install

Backend, Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt -r requirements-dev.txt
```

Frontend, Windows PowerShell:

```powershell
Set-Location frontend-next
npm install
Copy-Item .env.example .env.local
Set-Location ..
```

## 4. Run

Run the FastAPI backend first:

```powershell
.\.venv\Scripts\Activate.ps1
py -m uvicorn backend.src.app.main:app --reload --host 127.0.0.1 --port 8000
```

Run the Next.js frontend:

```powershell
Set-Location frontend-next
npm run dev
```

Open Next.js at `http://localhost:3000`.

## 5. Test

```powershell
py -m pytest backend/tests
py -m ruff check .
Set-Location frontend-next
npm run lint
npm run build
```

## Notes

- Next.js calls FastAPI only.
- FastAPI owns Supabase and Groq secrets.
- If Groq is not configured, article analysis and AI tools will return a clear backend error.
- If Supabase is not configured, health still works, but data endpoints will ask you to set Supabase environment variables.
