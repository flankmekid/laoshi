-- Laoshi V2 chat: durable turns, rolling summaries, memory provenance and consent.

alter table public.sessions
    add column if not exists mode text not null default 'free'
        check (mode in ('free', 'roleplay')),
    add column if not exists opened_by text not null default 'learner'
        check (opened_by in ('learner', 'teacher')),
    add column if not exists unread boolean not null default false,
    add column if not exists dismissed_at timestamptz,
    -- Covers every message up to and including rolling_summary_until.
    add column if not exists rolling_summary text,
    add column if not exists rolling_summary_until bigint not null default 0,
    -- Raised whenever something in the chat is forgotten. Extraction that started
    -- before the change sees a different epoch at commit time and discards its result.
    add column if not exists memory_epoch integer not null default 0;

-- Chats created before V2 carry their scenario in meta.
update public.sessions set mode = 'roleplay'
 where kind = 'chat' and mode = 'free' and meta ? 'scenario';

create table if not exists public.chat_turns (
    id uuid primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    session_id uuid not null references public.sessions (id) on delete cascade,
    status text not null default 'streaming'
        check (status in ('streaming', 'complete', 'interrupted', 'failed')),
    error text,
    lease_until timestamptz not null,
    created_at timestamptz not null default now(),
    finished_at timestamptz
);
-- The send lock lives in the database, so a second device cannot start a parallel reply.
create unique index if not exists chat_turns_one_active
    on public.chat_turns (session_id) where status = 'streaming';

alter table public.messages
    add column if not exists turn_id uuid references public.chat_turns (id) on delete set null,
    add column if not exists part smallint not null default 0,
    -- Set when the learner forgets something this message said.
    add column if not exists memory_excluded boolean not null default false;
create unique index if not exists messages_turn_part_idx
    on public.messages (turn_id, role, part) where turn_id is not null;

create table if not exists public.chat_images (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    session_id uuid references public.sessions (id) on delete cascade,
    message_id bigint references public.messages (id) on delete cascade,
    media_type text not null,
    content bytea not null,
    width integer not null,
    height integer not null,
    created_at timestamptz not null default now()
);
create index if not exists chat_images_message_idx on public.chat_images (message_id);

alter table public.memories
    add column if not exists session_id uuid references public.sessions (id) on delete set null,
    add column if not exists source_message_ids bigint[] not null default '{}',
    add column if not exists sensitive boolean not null default false,
    -- `pending` facts wait for consent and never reach a prompt.
    add column if not exists status text not null default 'active'
        check (status in ('active', 'pending')),
    -- `legacy` facts predate speaker checks, so their attribution is unverified.
    add column if not exists attribution text not null default 'legacy'
        check (attribution in ('learner', 'edited', 'legacy')),
    add column if not exists updated_at timestamptz not null default now();
create index if not exists memories_session_idx on public.memories (user_id, session_id);

-- Where a mistake was seen, so forgetting a chat can also lower its count.
create table if not exists public.mistake_events (
    id bigint generated always as identity primary key,
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    mistake_id bigint not null references public.mistakes (id) on delete cascade,
    session_id uuid references public.sessions (id) on delete set null,
    created_at timestamptz not null default now()
);
create index if not exists mistake_events_session_idx
    on public.mistake_events (user_id, session_id);

do $$
declare
    t text;
begin
    foreach t in array array['chat_turns', 'chat_images', 'mistake_events'] loop
        execute format('alter table public.%I enable row level security', t);
        execute format('drop policy if exists %I on public.%I', t || '_own', t);
        execute format(
            'create policy %I on public.%I for select to authenticated '
            'using ((select auth.uid()) = user_id)', t || '_own', t);
        execute format('grant select on public.%I to authenticated', t);
    end loop;
end
$$;
