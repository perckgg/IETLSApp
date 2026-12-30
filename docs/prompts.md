# Prompts

Prompt files live in `backend/src/app/prompts`.

- `vocabulary_extraction_prompt.md`
- `sentence_explanation_prompt.md`
- `example_generation_prompt.md`
- `paraphrase_prompt.md`
- `simplify_paragraph_prompt.md`

## Vocabulary extraction status

Current prompt version: `v3` in `backend/src/app/core/constants.py`.

The `v3` vocabulary prompt follows the compact-card/token optimization pass:

- Return JSON only, no markdown or prose.
- Select B1-C2 IELTS Reading vocabulary with lexical spread across nouns, verbs/phrasal verbs, adjectives/adverbs/participles and phrases.
- Keep `simple_explanation` as context meaning, max 22 words.
- Keep `original_sentence` as a short article excerpt, max 25 words.
- Keep `paraphrases` to max 3 IELTS-friendly equivalents.
- Keep `collocations` to max 2 short items.
- Do not generate `example_sentences` during extraction; examples should be generated on demand.

Backend also clamps AI output in `compact_candidate()` so models cannot make cards too large even if they ignore the prompt.

## Provider strategy

- Groq `llama-3.3-70b-versatile` uses the richer prompt.
- OpenRouter, Gemini, Cohere, Hugging Face and non-rich Groq models use budget/chunk prompts with short JSON keys.
- Fragile providers fall back to terms-only JSON if detailed compact output fails.

## Future prompt work

The next optimization step is a two-stage pipeline:

1. AI extracts candidate terms only.
2. Backend enriches with dictionary/cache data.
3. AI selects the context meaning and concise IELTS paraphrases from reduced data.
