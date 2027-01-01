# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

"Nhiệm vụ Hệ thống": a mobile-first web app for a 5–10 minute daily IELTS habit, with vocabulary review, listening dictation and recorded Speaking turns graded by Gemini.

Only part of the backend exists so far (`backend/`, T-05 to T-07, T-09 and part of T-08): schema, migrations, event log, AI ledger, health endpoint, the daily quest rules, the word review schedule, grading of word reviews and check questions, and the `packs` command. Dictation grading waits for T-03. There is no scheduler process, no quest endpoint and no `web/` yet. `packs/urban-heat-01/` is a draft of pack 1, not reviewed or approved; its audio comes from `packs/make_audio.py` (Kokoro, D-11). The previous app (IELTS Reading Coach) was removed from `main`; its last version is at the tag `legacy-reading-coach`. The files directly in `docs/` (outside `docs/new_docs/`) describe that old app: do not follow them.

## Docs

| File | Use it for |
| --- | --- |
| `docs/new_docs/00_decisions.md` | Shared decisions, D-xx. **Wins when another doc disagrees** |
| `docs/new_docs/01_product_spec.md` | Scope, user stories, FR/NFR (section 8), gates G0/G1 (section 9), tasks T-xx in working order (section 10) |
| `docs/new_docs/02_system_architecture.md` | Processes, data model, business core contract (section 4), Speaking flow (section 5) |
| `docs/new_docs/03_content_pedagogy_spec.md` | Topic pack JSON, `packs validate` rules V-xx, automatic grading (section 8) |
| `docs/new_docs/04_api_contract_ux_flows.md` | Endpoints, error codes, flows, display rules |
| `DEPLOYMENT_PLAN.md` | VPS, environment variables, CI/CD, backup, checklists |

- A decision marked "Đã chốt" is final. "Đề xuất" is still waiting for the owner: do not present it as settled, and say so when code depends on it.
- Before building something, read its FR, its task and the D-xx it cites. If the docs are wrong or silent, raise it and update the doc; do not decide silently in code.
- Write docs in Vietnamese. Add to the change log at the end of each doc you edit. Never renumber IDs or sections, because other docs cite them. Do not change the thresholds in 01 section 9.

## Rules for the code

**Stack:** Python 3.12 with FastAPI, SQLAlchemy 2.0, Alembic, `uv`, `ruff` (D-18); PostgreSQL 17; Next.js, Tailwind and PWA; `fsrs`; `ffmpeg`.

**Business core**
- Pure functions, with no HTTP or database access, tested with a fake clock. They live in `quest/core.py`, which must match 02 section 4.1, `quest/calendar.py`, `quest/srs.py` and `quest/grading.py`.
- `quest/daily.py` joins the core to the database: `open_quest` (API), `run_schedule` (scheduler), `advance_step`. Use these, and do not touch `learner_states` elsewhere.
- `quest/vocab.py` picks the words to review and updates `word_cards`. Never query how many words are overdue (FR-14).
- `quest/steps.py` builds and grades steps. Stored steps hold answers: send them to a client only through `review_step_for_client` and `check_step_for_client`. Grade in the same transaction as `advance_step`.
- `quest/packs.py` holds the pack format and rules V-01 to V-18, pure like the core. `quest/pack_cli.py` is the only code that writes `packs`, `pack_words` and `items`. Do not approve a pack unless the owner says it was reviewed.
- Code decides tasks, streaks, shields and target-word counts. The LLM only transcribes, checks ideas with quoted evidence and gives one suggestion. Never send it the target words.
- A valid submission keeps the streak. Passing or failing, or an AI error, never affects it.

**Database**
- PostgreSQL from day one. No SQLite, and no mocked database in tests: concurrency tests need the real one.
- Change the schema only through Alembic. Each migration must also work with the previous release.
- Lock the learner's `learner_states` row first, then read. Never call Gemini or Discord inside a transaction.
- Every submission is idempotent on `client_attempt_id`.

**Processes:** `web`, `api`, `scheduler` and `db`. Exactly one `scheduler`. Do not rely on in-memory state in `api`, because it can run several workers.

**Language (D-16)**
- The UI is English by default with a Vietnamese mode (`users.ui_lang`). No hard-coded UI strings: every key needs both languages, in both voices (`system`, `minimal`).
- Passages, audio, Speaking prompts and target words stay in English in both modes.
- Pack fields that depend on language have `_en` and `_vi`. The API returns the learner's language, in fields without a suffix.

**Privacy**
- Never write a learner's recording to disk or storage. Never log tokens, Discord codes, audio or transcripts.
- Ask for consent before the first recording. Use only the paid Gemini tier for voice.
- Reminders go by Discord direct message. Never post a learner's streak, missed day or result in a shared channel.

**UX:** never show overdue totals or debt, never invite more study after the quest is done, and never promise or predict a band score.

**Tests:** each Must FR needs at least one test that carries its ID. `mypy --strict` must pass.

## Working on this machine

- Windows. Containers run with **Kiri**, not Docker: `kiri compose ...`. The server uses Docker, with the same images.
- Disk space is scarce. Do not build production images locally (GitHub Actions does that), prefer small dependencies, and clean up test images and build cache.
- Node, Rust and `ffmpeg` were not installed on the host as of January 2027. Check before assuming them.
- `.gitignore` ignores `*.json` except a short allowlist. Topic packs and translation files need an exception, or they will silently stay out of Git.
- Reuse old code from the tag when it fits, for example `git checkout legacy-reading-coach -- frontend-next/src/components/ui`.

## Git

Do not add a Claude co-author or any other Claude attribution to commits or pull requests.

## Commands

Start the database from the repo root, then run the rest in `backend/`:

```powershell
kiri start
kiri compose -f deploy/compose.dev.yml up -d --wait
cd backend
uv sync
uv run alembic upgrade head      # needs DATABASE_URL, or backend/.env copied from .env.example
uv run uvicorn quest.api.main:create_app --factory --reload
```

| Check (CI runs all of them) | Command |
| --- | --- |
| Lint and format | `uv run ruff check .` and `uv run ruff format --check .` |
| Types | `uv run mypy` |
| Tests | `uv run pytest` |
| One test | `uv run pytest tests/test_concurrency.py -k reminder` |
| Models match migrations | `uv run alembic check` |
| Check a pack | `uv run packs validate ../packs/urban-heat-01` |
| New migration | `uv run alembic revision --autogenerate --rev-id 0002 -m "what changed"`, then read it: CHECK constraints are not detected |

- Tests create and drop their own databases on the dev server. They never touch the `quest` database, and they fail without a server.
- Mark a test with the requirement it covers: `@pytest.mark.req("FR-02")`. `tests/test_requirements.py` fails when every task citing a Must FR is ticked in 01 section 10 but no test carries its ID.
- Write events only through `quest.events.record_event`. A new event type goes into 02 section 3.3 first.
