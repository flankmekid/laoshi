-- Private story checkpoint and studio. The API validates all state transitions.
create table if not exists public.exchange_year (
    user_id uuid primary key references auth.users(id) on delete cascade,
    revision bigint not null default 0,
    state jsonb not null default '{}'::jsonb,
    updated_at timestamptz not null default now()
);
alter table public.exchange_year enable row level security;
revoke all on public.exchange_year from anon, authenticated;
