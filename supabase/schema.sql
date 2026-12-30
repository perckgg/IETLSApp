create extension if not exists pgcrypto;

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

create index if not exists idx_articles_user_created on articles(user_id, created_at desc);
create index if not exists idx_candidates_article on article_vocabulary_candidates(article_id);
create index if not exists idx_user_vocab_user_created on user_vocabulary(user_id, created_at desc);
create index if not exists idx_reviews_vocab_reviewed on vocabulary_reviews(user_vocabulary_id, reviewed_at desc);

create or replace function set_updated_at()
returns trigger as $$
begin
  new.updated_at = now();
  return new;
end;
$$ language plpgsql;

drop trigger if exists trg_profiles_updated_at on app_profiles;
create trigger trg_profiles_updated_at
before update on app_profiles
for each row execute function set_updated_at();

drop trigger if exists trg_articles_updated_at on articles;
create trigger trg_articles_updated_at
before update on articles
for each row execute function set_updated_at();

drop trigger if exists trg_user_vocabulary_updated_at on user_vocabulary;
create trigger trg_user_vocabulary_updated_at
before update on user_vocabulary
for each row execute function set_updated_at();
