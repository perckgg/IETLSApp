# API Contract

All routes are under `/api`.

- `GET /health`
- `POST /articles`
- `POST /articles/import-url`
- `GET /articles`
- `GET /articles/discover?topic=...&limit=...&from_date=YYYY-MM-DD&to_date=YYYY-MM-DD`
- `GET /articles/{article_id}`
- `DELETE /articles/{article_id}`
- `POST /articles/{article_id}/analyze?force=false&provider=groq&model=...`
- `GET /articles/jobs/{job_id}`
- `GET /articles/{article_id}/vocabulary-candidates`
- `GET /articles/{article_id}/export.pdf`
- `POST /articles/{article_id}/export/google-drive`
- `GET /dictionary/lookup?word=...`
- `POST /vocabulary/save`
- `GET /vocabulary`
- `PATCH /vocabulary/{vocab_id}`
- `DELETE /vocabulary/{vocab_id}`
- `GET /reviews/today`
- `POST /reviews/{user_vocabulary_id}/answer`
- `POST /ai/explain-sentence`
- `POST /ai/generate-examples`
- `POST /ai/paraphrases`
- `POST /ai/simplify-paragraph`
- `GET /progress/summary`

## Notes

- `POST /articles/{article_id}/analyze` returns an AI job. If a completed job exists for the same article/provider/model/prompt version and `force=false`, the backend returns cached analysis.
- Vocabulary extraction prompt version is currently `v3`.
- `GET /articles/{article_id}/vocabulary-candidates` returns compacted candidate fields suitable for the Reader card.
- Google Drive export is implemented but depends on Drive folder permissions for the configured service account.
