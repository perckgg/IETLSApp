# Development Phases

This implementation currently covers the guide's MVP phases:

1. Bootstrap
2. Supabase schema and repositories
3. Article management
4. Dictionary lookup
5. Multi-provider article analysis
6. Vocabulary notebook
7. Flashcard review
8. AI tools
9. Progress dashboard

## Current completed extensions

- URL import with article extraction.
- Article discovery by topic/source/date range.
- Streamlit LinguistNews UI for Discover, Library, Reader, Dictionary and Flashcards.
- Multi-provider AI support: Groq, Gemini, OpenRouter, Cohere and Hugging Face.
- Chunking/budget prompts for fragile or token-limited providers.
- Vocabulary quality guard for sparse/noun-only outputs.
- Compact vocabulary card optimization:
  - prompt version `v3`.
  - context meaning max 22 words.
  - context sentence max 25 words.
  - paraphrases max 3.
  - collocations max 2.
  - examples no longer requested during extraction.
- PDF export with POS-colored highlights and vocabulary cards.
- Google Drive export code path with service account support; currently waiting on folder permission verification.
- Next.js migrated UI under `frontend-next/` with Dashboard, Read, Vocabulary, Review, AI Tools and Settings.
- Backend CORS configured for Next.js local origins `http://localhost:3000` and `http://127.0.0.1:3000`.

## Recommended next phases

1. Dictionary-backed vocabulary pipeline:
   - AI extracts candidate terms only.
   - Backend enriches with cached dictionary data.
   - AI selects context meaning/paraphrases from reduced input.
2. On-demand card actions:
   - Explain.
   - Practice quiz.
   - More examples.
3. Frontend cleanup:
   - Compare remaining feature parity gaps against Streamlit.
   - Keep Streamlit as rollback until explicitly removed.
   - Add richer reader controls if needed: font size, color mode, ToC and focus mode.
4. Google Drive hardening:
   - Mock/integration tests.
   - Better permission diagnostics.
