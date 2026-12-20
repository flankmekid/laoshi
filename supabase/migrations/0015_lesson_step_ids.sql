-- Steps can now be added or moved without misplacing a learner. Rows saved by
-- older clients keep a null id and are read through the lesson's legacy order.
alter table public.lesson_progress add column if not exists step_id text;
