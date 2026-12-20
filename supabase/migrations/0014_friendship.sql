-- Keep only counts. Removing a conversation cannot take away earned friendship.
create table if not exists public.friendship_days (
    user_id uuid not null references auth.users(id) on delete cascade,
    character_id uuid not null references public.characters(id) on delete cascade,
    study_day date not null,
    points smallint not null check (points between 1 and 5),
    primary key (user_id, character_id, study_day)
);
alter table public.friendship_days enable row level security;
revoke all on public.friendship_days from anon, authenticated;

-- Use the installation's default study zone for historical turns.
insert into public.friendship_days (user_id, character_id, study_day, points)
select t.user_id, c.id, (t.created_at at time zone 'Europe/Bucharest')::date,
       least(5, count(*))
from public.chat_turns t
join public.sessions s on s.id = t.session_id and s.user_id = t.user_id
join public.characters c on c.user_id = t.user_id and c.id::text = s.meta->>'character_id'
where t.status = 'complete' and s.kind = 'chat'
  and exists (select 1 from public.messages m where m.turn_id = t.id and m.role = 'user')
group by 1, 2, 3
on conflict do nothing;
