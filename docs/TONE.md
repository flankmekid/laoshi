# Tone scoring (Phase 4)

This is an **experimental local tone check** for spoken Chinese answers in review practice
and chat. It is not the final Phase 4 spike. PLAN.md asks for a time-boxed comparison of
MFA + parselmouth against a cloud pronunciation API; that comparison has not been completed
with real recordings. This document records what was built, how it works, and what is still
unproven.

## What works now

- `services/stt` requests word timestamps from faster-whisper and returns them beside the text.
- `POST /api/voice/stt` accepts an optional `tone=true` form field. If the STT result contains
  Chinese word timings, the API analyses the audio and returns a `tones` report.
- `web/src/lib/components/VoiceRecorder.svelte` sends `tone=true`; the report is passed to the
  caller.
- `web/src/lib/components/ToneFeedback.svelte` renders one cell per spoken hanzi: the character,
  pinyin, expected tone, whether the pitch shape matched, and the learner's pitch curve over a
  dashed target curve.
- Review practice and chat show the report with the spoken answer. The report is ephemeral; it
  is not stored in the database and is lost on reload.
- With voice on and local STT selected, a voice answer in `Review with laoshi` or
  `Chat with laoshi` shows the tone check below the user message / practice grade.

## Pipeline

1. faster-whisper transcribes with `word_timestamps=True`.
2. `api/app/services/tone.py` turns each word into one equal-time slice per hanzi. This is the
   alignment seam (`syllables_from_words`); an MFA aligner can replace it later without changing
   the API or UI contract.
3. `imageio-ffmpeg` converts the upload to 16 kHz mono WAV in a temporary directory.
4. parselmouth extracts F0 on a 10 ms grid. F0 is converted to semitones relative to the
   speaker's median F0.
5. Simple contour rules classify each syllable as tone 1–5 or unclear, using slope, range,
   mean relative height, and whether the minimum is a mid-syllable dip. This is a rule-based
   classifier, not a trained model.
6. The report records, per syllable: expected tone, predicted tone, `correct` / `close` /
   `wrong` / `unclear`, a score (1, 0.5, or 0), confidence, start/end time, and a normalised pitch
   curve. `correct` means the predicted tone equals the expected tone; `close` uses a small set
   of acoustically confusable pairs (2/3, 3/4, 3/5).
7. The UI draws the user's curve solid and the expected tone shape dashed, both on a fixed
   semitone scale. The target shapes are illustrative, not measured averages.

Example response fragment:

```json
{
  "experimental": true,
  "provider": "local-whisper-parselmouth",
  "accuracy": 1.0,
  "pitch_scale": { "min": -12.0, "max": 12.0 },
  "syllables": [
    {
      "char": "你",
      "pinyin": "nǐ",
      "expected_tone": 3,
      "predicted_tone": 3,
      "status": "correct",
      "score": 1.0,
      "confidence": 0.72,
      "start": 0.0,
      "end": 0.5,
      "points": [{ "t": 0.0, "st": 1.79 }, { "t": 1.0, "st": 3.02 }]
    }
  ]
}
```

## Why this is not the plan's spike yet

- **MFA (Option A) is not installed.** MFA is a large conda/Kaldi dependency and was not part of
  the homelab image here. The current alignment uses Whisper word timings instead. Word
  timestamps are coarser than MFA phone boundaries and can be wrong on mixed speech.
- **No cloud pronunciation API (Option B) was selected or tested.** There is no provider key in
  the project. The cloud STT fallback also returns no word timings, so tone feedback silently
  disappears when STT is set to cloud.
- **No real-learner recordings have been evaluated.** The pipeline was checked with synthetic
  tone contours and a fake microphone, not with a speaker whose tones were independently
  labelled. Accuracy numbers the API returns are agreement with the rule classifier, not
  validated pronunciation accuracy.

## Limitations

- The rules can confuse tone 2 and tone 3, and tone 3 and neutral, especially in short
  unstressed syllables. Unclear syllables are labelled `unclear` instead of being guessed.
- Only voiced F0 is used. Whispered or creaky speech may produce no usable contour.
- Pinyin tone numbers come from pypinyin per STT word; tone sandhi is applied within a word, not
  across the whole utterance. A wrong STT transcript therefore also produces the wrong target
  tones.
- The report is recomputed on each recording, is not persisted, and does not feed the
  `mistakes` table yet.
- It requires `VOICE_ENABLED=true`, voice in Customize, and the local STT provider. It adds
  ffmpeg/parselmouth load to the API container; the API image uses `imageio-ffmpeg` and
  `praat-parselmouth`.

## Next steps for the spike

1. Record a small set of Mandarin learner answers (ordinary phone recordings are fine) and have
   a teacher label the tones of each syllable.
2. Measure the rule classifier against those labels, with attention to tones 2/3/5.
3. Decide whether to keep the Whisper alignment or add MFA and compare the two; compare a cloud
   pronunciation provider only if it returns per-syllable tone results.
4. If tone feedback proves reliable enough, persist per-syllable results and feed confident tone
   errors into `mistakes` (category `tone`). Until then it stays experimental and labelled as
   such in the UI.

## Tests

- `api/tests/test_tone.py` covers syllable mapping/pinyin, the rule classifier on synthetic
  contours, and the ffmpeg + parselmouth pipeline on generated audio.
- The browser integration was exercised with Chromium's fake microphone in both review practice
  and chat: a voice answer produced a tone report with two matching syllables.
