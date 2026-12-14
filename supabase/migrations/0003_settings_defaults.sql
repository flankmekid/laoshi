-- New profile settings: autoplay word on reveal (default on) and theme
-- (default follows the OS). Existing explicit values are preserved.
alter table public.profiles
    alter column settings set default
    '{"new_words_per_day":10,"known_stability_days":21,"voice_enabled":false,"stt_provider":"local","tts_provider":"local","llm_model":null,"autoplay_word_on_reveal":true,"theme":"system"}'::jsonb;

update public.profiles
   set settings = jsonb_build_object(
       'autoplay_word_on_reveal', true,
       'theme', 'system'
   ) || settings
 where not (settings ? 'autoplay_word_on_reveal')
    or not (settings ? 'theme');
