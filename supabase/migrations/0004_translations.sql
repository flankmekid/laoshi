-- Full English translations for laoshi messages and idle lines, stored in the
-- same LLM reply as the Chinese text. The Translations setting defaults to Auto.
alter table public.messages add column if not exists translation text;
alter table public.idle_lines add column if not exists translation text;

alter table public.profiles
    alter column settings set default
    '{"new_words_per_day":10,"known_stability_days":21,"voice_enabled":false,"stt_provider":"local","tts_provider":"local","llm_model":null,"autoplay_word_on_reveal":true,"theme":"system","translations":"auto"}'::jsonb;

update public.profiles
   set settings = jsonb_build_object('translations', 'auto') || settings
 where not (settings ? 'translations');
