-- Notebook, Ink gallery, lessons, rewards, and the default teacher for new accounts.

create table if not exists public.notebook_entries (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    kind text not null check (kind in ('word', 'sentence', 'song', 'reading', 'note')),
    title text not null check (length(btrim(title)) > 0),
    body text not null default '',
    word_id bigint references public.words (id) on delete set null,
    session_id uuid references public.sessions (id) on delete set null,
    data jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists notebook_entries_user_idx
    on public.notebook_entries (user_id, created_at desc);

create table if not exists public.ink_pieces (
    id uuid primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    mode text not null check (mode in ('trace', 'recall', 'free')),
    text text not null default '',
    strokes jsonb not null,
    settings jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now()
);
create index if not exists ink_pieces_user_idx
    on public.ink_pieces (user_id, created_at desc);

create table if not exists public.lesson_progress (
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    lesson_id text not null,
    status text not null default 'started' check (status in ('started', 'skipped', 'complete')),
    step integer not null default 0,
    results jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now(),
    completed_at timestamptz,
    primary key (user_id, lesson_id)
);

-- XP and coins share one append-only ledger. `ref_key` makes every award happen once.
create table if not exists public.reward_ledger (
    id bigint generated always as identity primary key,
    user_id uuid not null references auth.users (id) on delete cascade,
    ref_key text not null,
    reason text not null,
    xp integer not null default 0 check (xp >= 0),
    coins integer not null default 0,
    created_at timestamptz not null default now(),
    unique (user_id, ref_key)
);
create index if not exists reward_ledger_time_idx
    on public.reward_ledger (user_id, created_at desc);

create table if not exists public.unlocks (
    user_id uuid not null references auth.users (id) on delete cascade,
    item_id text not null,
    created_at timestamptz not null default now(),
    primary key (user_id, item_id)
);

-- A character whose avatar parts were customized keeps the layered rig.
update public.characters
   set avatar_parts = avatar_parts || '{"renderer":"rig"}'::jsonb
 where not avatar_parts ? 'renderer'
   and ((avatar_parts - 'accessory') <> '{}'::jsonb
        or coalesce(avatar_parts ->> 'accessory', 'none') <> 'none');

-- New accounts meet 林月. Existing names and personalities are never touched.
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
    select new.id, '林月', '',
           '{"correction_strictness":"inline","pace":0.5,"switch_speed":0.5}'::jsonb, true
     where not exists (select 1 from public.characters where user_id = new.id);

    return new;
end;
$$;

do $$
declare
    t text;
begin
    foreach t in array array['notebook_entries', 'ink_pieces', 'lesson_progress',
                             'reward_ledger', 'unlocks'] loop
        execute format('alter table public.%I enable row level security', t);
        execute format('drop policy if exists %I on public.%I', t || '_own', t);
        execute format(
            'create policy %I on public.%I for select to authenticated '
            'using ((select auth.uid()) = user_id)', t || '_own', t);
        execute format('grant select on public.%I to authenticated', t);
    end loop;
end
$$;
