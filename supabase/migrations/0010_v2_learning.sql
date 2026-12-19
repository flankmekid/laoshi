-- Laoshi V2 learning: versioned review writes, per-skill evidence and schedules,
-- chat word suggestions. Additive only: no existing column or row is removed.

-- Optimistic lock for a card. Two devices that graded the same version cannot both win.
alter table public.user_words add column if not exists version integer not null default 0;

alter table public.review_logs add column if not exists event_id uuid;
create unique index if not exists review_logs_event_idx
    on public.review_logs (user_id, event_id) where event_id is not null;

-- One schedule per skill and item. Recognition stays in user_words.
-- Handwriting is keyed by character, so 月 is shared by every word that uses it.
create table if not exists public.skill_cards (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    skill text not null check (skill in
        ('meaning', 'listening', 'pronunciation', 'production', 'context', 'handwriting')),
    item_key text not null,
    word_id bigint references public.words (id) on delete cascade,
    character text,
    state smallint not null default 1 check (state in (1, 2, 3)),
    step smallint,
    stability double precision,
    difficulty double precision,
    due timestamptz not null default now(),
    last_review timestamptz,
    reps integer not null default 0,
    lapses integer not null default 0,
    last_rating smallint check (last_rating between 1 and 4),
    version integer not null default 0,
    created_at timestamptz not null default now(),
    unique (user_id, skill, item_key),
    check ((skill = 'handwriting' and character is not null)
        or (skill <> 'handwriting' and word_id is not null))
);
create index if not exists skill_cards_due_idx on public.skill_cards (user_id, due);

-- Every piece of evidence, graded or not. `rating` is set only for explicit recall.
create table if not exists public.skill_events (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    event_id uuid not null,
    skill text not null check (skill in
        ('recognition', 'meaning', 'listening', 'pronunciation', 'production', 'context', 'handwriting')),
    word_id bigint references public.words (id) on delete cascade,
    character text,
    source text not null check (source in
        ('review', 'practice', 'chat', 'lookup', 'ink', 'lesson', 'reader', 'test')),
    assistance text not null default 'none' check (assistance in
        ('none', 'hint', 'translation', 'trace', 'lookup')),
    result text not null check (result in ('success', 'partial', 'fail', 'exposure', 'uncertain')),
    rating smallint check (rating between 1 and 4),
    duration_ms integer,
    session_id uuid references public.sessions (id) on delete set null,
    detail jsonb not null default '{}'::jsonb,
    occurred_at timestamptz not null default now(),
    recorded_at timestamptz not null default now(),
    unique (user_id, event_id)
);
create index if not exists skill_events_word_idx
    on public.skill_events (user_id, word_id, occurred_at desc);
create index if not exists skill_events_time_idx
    on public.skill_events (user_id, occurred_at desc);

-- Existing reviews become recognition history. md5 of the log id gives a stable
-- event id, so running this twice inserts nothing new.
insert into public.skill_events
    (user_id, event_id, skill, word_id, source, assistance, result, rating, duration_ms, occurred_at)
select r.user_id, md5('review-log:' || r.id)::uuid, 'recognition', uw.word_id, 'review', 'none',
       case when r.rating = 1 then 'fail' when r.rating = 2 then 'partial' else 'success' end,
       r.rating, r.duration_ms, r.reviewed_at
  from public.review_logs r
  join public.user_words uw on uw.id = r.user_word_id
on conflict (user_id, event_id) do nothing;

-- Words that chat suggests for the deck. One row per word keeps sources deduplicated.
create table if not exists public.word_suggestions (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    word_id bigint not null references public.words (id) on delete cascade,
    session_id uuid references public.sessions (id) on delete set null,
    context text not null default '',
    encounters integer not null default 1,
    lookups integer not null default 0,
    status text not null default 'candidate'
        check (status in ('candidate', 'suggested', 'approved', 'skipped')),
    study_day date,
    created_card boolean not null default false,
    first_seen timestamptz not null default now(),
    last_seen timestamptz not null default now(),
    decided_at timestamptz,
    unique (user_id, word_id)
);
create index if not exists word_suggestions_day_idx
    on public.word_suggestions (user_id, study_day, status);

do $$
declare
    t text;
begin
    foreach t in array array['skill_cards', 'skill_events', 'word_suggestions'] loop
        execute format('alter table public.%I enable row level security', t);
        execute format('drop policy if exists %I on public.%I', t || '_own', t);
        execute format(
            'create policy %I on public.%I for select to authenticated '
            'using ((select auth.uid()) = user_id)', t || '_own', t);
        execute format('grant select on public.%I to authenticated', t);
    end loop;
end
$$;
