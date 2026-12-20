-- Moments a learner reached once. They stay after a word lapses. Coins are paid when one is opened.
create table if not exists public.keepsakes (
    user_id uuid not null references auth.users(id) on delete cascade,
    id text not null,
    words jsonb not null default '[]'::jsonb,
    reached_at timestamptz not null default now(),
    seen_at timestamptz,
    primary key (user_id, id)
);
alter table public.keepsakes enable row level security;
revoke all on public.keepsakes from anon, authenticated;
