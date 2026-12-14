-- Adaptive placement test state and the placement word source.
create table if not exists public.placement_tests (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
    state jsonb not null default '{}'::jsonb,
    current_item jsonb,
    result_band smallint check (result_band between 0 and 9),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);
create index if not exists placement_tests_user_idx
    on public.placement_tests (user_id, created_at desc);

alter table public.placement_tests enable row level security;
drop policy if exists placement_tests_own on public.placement_tests;
create policy placement_tests_own on public.placement_tests
    for all to authenticated
    using ((select auth.uid()) = user_id)
    with check ((select auth.uid()) = user_id);
grant select, insert, update, delete on public.placement_tests to authenticated;

do $$
declare
    constraint_row record;
begin
    for constraint_row in
        select conname
          from pg_constraint
         where conrelid = 'public.user_words'::regclass
           and contype = 'c'
           and pg_get_constraintdef(oid) ilike '%added_from%'
    loop
        execute format(
            'alter table public.user_words drop constraint %I',
            constraint_row.conname
        );
    end loop;
end
$$;

alter table public.user_words
    add constraint user_words_added_from_check
    check (added_from in ('review', 'chat', 'reader', 'pdf', 'placement'));
