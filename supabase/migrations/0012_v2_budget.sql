-- Metered spending. A request reserves its worst case before dispatch and settles after.
-- A reservation that never settles (crash) keeps counting, which errs on the safe side.

create table if not exists public.usage_days (
    user_id uuid not null references auth.users (id) on delete cascade,
    day date not null,
    reserved_usd numeric(12, 6) not null default 0 check (reserved_usd >= 0),
    spent_usd numeric(12, 6) not null default 0 check (spent_usd >= 0),
    primary key (user_id, day)
);

create table if not exists public.usage_ledger (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    day date not null,
    purpose text not null,
    provider text not null,
    model text not null,
    reserved_usd numeric(12, 6) not null check (reserved_usd >= 0),
    actual_usd numeric(12, 6) check (actual_usd >= 0),
    detail jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    settled_at timestamptz
);
create index if not exists usage_ledger_user_day_idx on public.usage_ledger (user_id, day);

do $$
declare
    t text;
begin
    foreach t in array array['usage_days', 'usage_ledger'] loop
        execute format('alter table public.%I enable row level security', t);
        execute format('drop policy if exists %I on public.%I', t || '_own', t);
        execute format(
            'create policy %I on public.%I for select to authenticated '
            'using ((select auth.uid()) = user_id)', t || '_own', t);
        execute format('grant select on public.%I to authenticated', t);
    end loop;
end
$$;
