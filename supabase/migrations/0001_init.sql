-- laoshi schema, row level security, and pgvector (PLAN section 4).
-- Applied by the API on start, or with `supabase db push` if you prefer the CLI.
-- Run as the Supabase postgres role.

create schema if not exists extensions;
create extension if not exists vector with schema extensions;
set search_path = public, extensions;

-- ---------------------------------------------------------------------------
-- profiles
-- ---------------------------------------------------------------------------
create table if not exists public.profiles (
    user_id uuid primary key default auth.uid() references auth.users (id) on delete cascade,
    display_name text,
    avatar_url text,
    created_at timestamptz not null default now(),
    settings jsonb not null default
        '{"new_words_per_day":10,"known_stability_days":21,"voice_enabled":false,"stt_provider":"local","tts_provider":"local","llm_model":null}'::jsonb
);

-- ---------------------------------------------------------------------------
-- characters
-- ---------------------------------------------------------------------------
create table if not exists public.characters (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    name text not null check (length(btrim(name)) > 0),
    personality text not null default '',
    teaching_style jsonb not null default
        '{"correction_strictness":"inline","pace":0.5,"switch_speed":0.5}'::jsonb,
    voice_id text,
    avatar_parts jsonb not null default '{}'::jsonb,
    active boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create unique index if not exists characters_one_active
    on public.characters (user_id) where active;

-- ---------------------------------------------------------------------------
-- words: the shared dictionary. HSK rows have hsk_band; CC-CEDICT rows don't.
-- hsk_band 7 is the HSK 7-9 list; the syllabus does not split it into 7/8/9.
-- ---------------------------------------------------------------------------
create table if not exists public.words (
    id bigint generated always as identity primary key,
    hanzi text not null,
    traditional text,
    pinyin text not null,
    pinyin_numbered text,
    pinyin_plain text not null default '',
    meanings jsonb not null default '[]'::jsonb,
    hsk_band smallint check (hsk_band between 1 and 9),
    frequency_rank integer,
    source text not null,
    pos jsonb not null default '[]'::jsonb,
    example_zh text,
    example_pinyin text,
    example_en text,
    created_at timestamptz not null default now(),
    unique (hanzi, pinyin)
);
create index if not exists words_hanzi_idx on public.words (hanzi);
create index if not exists words_pinyin_plain_idx on public.words (pinyin_plain);
create index if not exists words_hsk_band_idx on public.words (hsk_band);

-- ---------------------------------------------------------------------------
-- user_words: FSRS card state (FSRS-5) plus the derived `known` flag.
-- `known` is maintained by a trigger from stability and the last rating, using
-- profiles.settings.known_stability_days (PLAN 5.2). It is not an editable input.
-- ---------------------------------------------------------------------------
create table if not exists public.user_words (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    word_id bigint not null references public.words (id) on delete cascade,
    state smallint not null default 1 check (state in (1, 2, 3)),
    step smallint,
    stability double precision,
    difficulty double precision,
    due timestamptz not null default now(),
    last_review timestamptz,
    reps integer not null default 0,
    lapses integer not null default 0,
    last_rating smallint check (last_rating between 1 and 4),
    known boolean not null default false,
    added_from text not null default 'review'
        check (added_from in ('review', 'chat', 'reader', 'pdf')),
    created_at timestamptz not null default now(),
    unique (user_id, word_id)
);
create index if not exists user_words_due_idx on public.user_words (user_id, due);
create index if not exists user_words_known_idx on public.user_words (user_id, known);

-- ---------------------------------------------------------------------------
-- review_logs
-- ---------------------------------------------------------------------------
create table if not exists public.review_logs (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    user_word_id bigint not null references public.user_words (id) on delete cascade,
    rating smallint not null check (rating between 1 and 4),
    reviewed_at timestamptz not null default now(),
    elapsed_days double precision not null default 0,
    scheduled_days double precision not null default 0,
    duration_ms integer
);
create index if not exists review_logs_user_time_idx
    on public.review_logs (user_id, reviewed_at desc);

-- ---------------------------------------------------------------------------
-- sessions and messages
-- ---------------------------------------------------------------------------
create table if not exists public.sessions (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    kind text not null check (kind in ('review', 'chat', 'reader', 'test')),
    topic text,
    started_at timestamptz not null default now(),
    ended_at timestamptz,
    summary text,
    meta jsonb not null default '{}'::jsonb
);
create index if not exists sessions_user_started_idx
    on public.sessions (user_id, started_at desc);

create table if not exists public.messages (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    session_id uuid not null references public.sessions (id) on delete cascade,
    role text not null check (role in ('user', 'assistant', 'system')),
    text text not null,
    tokens jsonb not null default '[]'::jsonb,
    audio_url text,
    expression text,
    extra jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);
create index if not exists messages_session_idx on public.messages (session_id, created_at);

-- ---------------------------------------------------------------------------
-- memories (pgvector)
-- ---------------------------------------------------------------------------
create table if not exists public.memories (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    kind text not null check (kind in ('fact', 'preference', 'mistake_pattern', 'event')),
    content text not null,
    importance smallint not null default 3 check (importance between 1 and 5),
    embedding vector(384),
    last_used timestamptz,
    created_at timestamptz not null default now()
);
create index if not exists memories_embedding_idx
    on public.memories using hnsw (embedding vector_cosine_ops);
create index if not exists memories_user_idx on public.memories (user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- mistakes
-- ---------------------------------------------------------------------------
create table if not exists public.mistakes (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    category text not null
        check (category in ('tone', 'measure_word', 'word_order', 'vocab', 'grammar')),
    example text not null default '',
    correction text not null default '',
    count integer not null default 1,
    last_seen timestamptz not null default now(),
    created_at timestamptz not null default now()
);
create index if not exists mistakes_user_idx on public.mistakes (user_id, last_seen desc);

-- ---------------------------------------------------------------------------
-- tests and results
-- ---------------------------------------------------------------------------
create table if not exists public.tests (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    hsk_band smallint not null check (hsk_band between 1 and 9),
    kind text not null default 'band' check (kind in ('band')),
    items jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);
create index if not exists tests_user_idx on public.tests (user_id, created_at desc);

create table if not exists public.test_results (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    test_id uuid not null references public.tests (id) on delete cascade,
    score double precision not null check (score between 0 and 100),
    passed boolean not null default false,
    item_results jsonb not null default '[]'::jsonb,
    created_at timestamptz not null default now()
);
create index if not exists test_results_test_idx on public.test_results (test_id);

-- ---------------------------------------------------------------------------
-- idle_lines
-- ---------------------------------------------------------------------------
create table if not exists public.idle_lines (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    hsk_band smallint not null check (hsk_band between 1 and 9),
    character_id uuid not null references public.characters (id) on delete cascade,
    text text not null,
    tokens jsonb not null default '[]'::jsonb,
    expression text not null default 'neutral',
    created_at timestamptz not null default now(),
    used_count integer not null default 0,
    last_used timestamptz
);
create index if not exists idle_lines_pool_idx
    on public.idle_lines (user_id, hsk_band, character_id, created_at desc);

-- ---------------------------------------------------------------------------
-- derived `known` flag
-- ---------------------------------------------------------------------------
create or replace function public.laoshi_set_known()
returns trigger
language plpgsql
set search_path = public
as $$
declare
    threshold double precision;
begin
    select coalesce((settings ->> 'known_stability_days')::double precision, 21)
      into threshold
      from public.profiles
     where user_id = new.user_id;
    new.known := coalesce(new.stability, 0) >= coalesce(threshold, 21)
                 and coalesce(new.last_rating, 0) <> 1;
    return new;
end;
$$;

drop trigger if exists user_words_set_known on public.user_words;
create trigger user_words_set_known
    before insert or update of stability, last_rating, user_id
    on public.user_words
    for each row execute function public.laoshi_set_known();

create or replace function public.laoshi_on_settings_change()
returns trigger
language plpgsql
set search_path = public
as $$
declare
    threshold double precision := coalesce((new.settings ->> 'known_stability_days')::double precision, 21);
begin
    if coalesce((old.settings ->> 'known_stability_days')::double precision, 21)
       is distinct from threshold then
        update public.user_words
           set known = (coalesce(stability, 0) >= threshold and coalesce(last_rating, 0) <> 1)
         where user_id = new.user_id;
    end if;
    return new;
end;
$$;

drop trigger if exists profiles_sync_known on public.profiles;
create trigger profiles_sync_known
    after update of settings on public.profiles
    for each row execute function public.laoshi_on_settings_change();

create or replace function public.laoshi_touch_updated_at()
returns trigger language plpgsql as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

drop trigger if exists characters_touch_updated_at on public.characters;
create trigger characters_touch_updated_at
    before update on public.characters
    for each row execute function public.laoshi_touch_updated_at();

-- ---------------------------------------------------------------------------
-- first sign-in: profile + default character. The owner creates the single auth
-- user in the Supabase dashboard; this trigger runs for that insert.
-- ---------------------------------------------------------------------------
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into public.profiles (user_id, display_name)
    values (new.id, nullif(split_part(coalesce(new.email, ''), '@', 1), ''))
    on conflict (user_id) do nothing;

    insert into public.characters (user_id, name, personality, teaching_style, active)
    select new.id,
           'Laoshi',
           'Warm, patient and playful. Loves small jokes and celebrates effort.',
           '{"correction_strictness":"inline","pace":0.5,"switch_speed":0.5}'::jsonb,
           true
     where not exists (select 1 from public.characters where user_id = new.id);

    return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- Row Level Security: every user-owned table allows only auth.uid() = user_id.
-- The API uses the Postgres role (like the service role, it bypasses RLS) but
-- always filters by the verified user id. RLS is the second line of defence for
-- anything that talks to Supabase directly with a user's JWT.
-- ---------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.characters enable row level security;
alter table public.user_words enable row level security;
alter table public.review_logs enable row level security;
alter table public.sessions enable row level security;
alter table public.messages enable row level security;
alter table public.memories enable row level security;
alter table public.mistakes enable row level security;
alter table public.tests enable row level security;
alter table public.test_results enable row level security;
alter table public.idle_lines enable row level security;
alter table public.words enable row level security;

drop policy if exists profiles_own on public.profiles;
create policy profiles_own on public.profiles
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists characters_own on public.characters;
create policy characters_own on public.characters
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists user_words_own on public.user_words;
create policy user_words_own on public.user_words
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists review_logs_own on public.review_logs;
create policy review_logs_own on public.review_logs
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists sessions_own on public.sessions;
create policy sessions_own on public.sessions
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists messages_own on public.messages;
create policy messages_own on public.messages
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists memories_own on public.memories;
create policy memories_own on public.memories
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists mistakes_own on public.mistakes;
create policy mistakes_own on public.mistakes
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists tests_own on public.tests;
create policy tests_own on public.tests
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists test_results_own on public.test_results;
create policy test_results_own on public.test_results
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

drop policy if exists idle_lines_own on public.idle_lines;
create policy idle_lines_own on public.idle_lines
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);

-- words is a shared dictionary: read-only for signed-in users.
drop policy if exists words_read on public.words;
create policy words_read on public.words
    for select to authenticated using (true);

-- ---------------------------------------------------------------------------
-- Table privileges for the browser-facing roles. RLS still restricts the rows.
-- ---------------------------------------------------------------------------
grant usage on schema public to authenticated;
grant select on public.words to authenticated;
grant select, insert, update, delete on
    public.profiles, public.characters, public.user_words, public.review_logs,
    public.sessions, public.messages, public.memories, public.mistakes,
    public.tests, public.test_results, public.idle_lines
    to authenticated;
grant usage, select on all sequences in schema public to authenticated;
