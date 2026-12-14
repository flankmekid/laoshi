-- FSRS learning steps for new cards, Anki-style ("1m 10m"). The scheduler
-- defaults are 1m then 10m; the value can be changed under Customize > Advanced.
alter table public.profiles
    alter column settings set default
    '{"new_words_per_day":10,"known_stability_days":21,"voice_enabled":false,"stt_provider":"local","tts_provider":"local","llm_model":null,"autoplay_word_on_reveal":true,"theme":"system","translations":"auto","onboarding_step":"theme","onboarding_completed":false,"placement_band":0,"learning_steps":"1m 10m"}'::jsonb;

update public.profiles
   set settings = jsonb_build_object('learning_steps', '1m 10m') || settings
 where not (settings ? 'learning_steps');
