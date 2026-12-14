-- Persistent chats: user-visible titles, a reopenable ended state, and the
-- incremental memory-extraction marker (messages at or below it are already
-- processed, so a reopened chat never re-extracts them).
alter table public.sessions add column if not exists title text;
alter table public.sessions add column if not exists last_extracted_message_id bigint;

create index if not exists sessions_chat_history_idx
    on public.sessions (user_id, kind, started_at desc);
