-- Onboarding state lives in profile settings. New accounts start at the theme
-- step; accounts that already existed keep running without being sent through
-- setup again (they can use "Run setup again" in Customize).
alter table public.profiles
    alter column settings set default
    '{"new_words_per_day":10,"known_stability_days":21,"voice_enabled":false,"stt_provider":"local","tts_provider":"local","llm_model":null,"autoplay_word_on_reveal":true,"theme":"system","translations":"auto","onboarding_step":"theme","onboarding_completed":false,"placement_band":0}'::jsonb;

update public.profiles
   set settings = jsonb_build_object(
       'onboarding_step', 'done',
       'onboarding_completed', true,
       'placement_band', 0
   ) || settings
 where not (settings ? 'onboarding_completed');
