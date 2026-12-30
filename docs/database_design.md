# Database Design

The schema is in [supabase/schema.sql](/C:/Working/IELTSApp/supabase/schema.sql).

The app is personal-first but includes `user_id` on learning tables so it can later move to Supabase Auth and multi-user mode.

## Current vocabulary-related tables

- `dictionary_cache`: raw dictionary provider responses, keyed by provider/query.
- `dictionary_entries`: normalized dictionary headword data.
- `dictionary_senses`: definitions/examples/synonyms/antonyms attached to dictionary entries.
- `ai_analysis_jobs`: cached AI analysis jobs by article/provider/model/prompt version.
- `article_vocabulary_candidates`: context-specific vocabulary cards for an article.
- `user_vocabulary`: words saved by the user.
- `vocabulary_reviews`: SRS review history.

## Current optimization status

The token/card optimization pass did not add new tables. It keeps the existing `article_vocabulary_candidates` table and stores compacted values there:

- `simple_explanation`: context meaning, clamped to 22 words.
- `original_sentence`: clamped to 25 words.
- `paraphrases`: clamped to 3 items.
- `collocations`: clamped to 2 items.
- `example_sentences`: no longer requested from the extraction prompt; retained only for old rows or fallback data.

## Possible future schema

The guide suggests `article_vocab_cards` and `vocab_interactions`. For now this app can either:

- add those tables when card interactions become richer, or
- extend `article_vocabulary_candidates` with status/interaction columns.

Recommended trigger for adding new tables: when `Explain`, `Practice`, `Ignore`, or per-card interaction analytics need durable storage.
