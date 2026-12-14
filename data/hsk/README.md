# Seed data

Three open datasets are committed here. All licences were checked before committing.

## HSK 3.0 vocabulary: `hsk3_words.json`

- Source: [itsyujay/hsk3-vocabulary](https://github.com/itsyujay/hsk3-vocabulary), data version 2026.11.7,
  built from the 2025 HSK syllabus (《中文水平考试 HSK 考试大纲》, CLEC).
- Licence: CC BY 4.0 (`LICENSE-hsk3-vocabulary.txt`; attribution in `SOURCES-hsk3-vocabulary.md`).
- Credit line required by the licence: "HSK 3.0 word data: hsk3-vocabulary by Yujay
  (hanzidrill.com/open-data), CC BY 4.0."
- The published syllabus groups levels 7-9 into one list (5,600 words). The dataset has levels
  1-6 and `"7-9"`. `hsk_band` is the integer 1-6, and 7 means "HSK 7-9". The UI renders band 7 as
  "HSK 7-9". There is no open split of the 7-9 list into separate bands 7, 8 and 9.
- Transformations in `hsk3_words.json`:
  - Levels are mapped to the integer band above.
  - The 41 repeated (hanzi, pinyin) pairs are merged into one row; meanings and parts of speech
    are combined and the lowest band is kept. 11,000 syllabus entries become 10,959 word rows.
  - Only the fields the app uses are kept: hanzi, traditional, pinyin (tone marks and tone numbers),
    meanings, band, example sentence, part of speech, tags, HSK 2.0 level, and the change flag.

Rebuild from the source (the raw download is not committed):

```sh
curl -L -o data/hsk/raw/hsk3_words.json \
  https://raw.githubusercontent.com/itsyujay/hsk3-vocabulary/main/data/hsk3_words.json
python data/hsk/tools/build_hsk3.py
```

## SUBTLEX-CH word frequencies: `subtlex_ch_words.txt.gz`

- Source: [SUBTLEX-CH](https://doi.org/10.1371/journal.pone.0010729) by Cai & Brysbaert
  (2010), downloaded from the PLOS Figshare record. See
  [`SOURCES-subtlex-ch.md`](SOURCES-subtlex-ch.md) for the exact file and attribution.
- Licence: CC BY 4.0 (`CC-BY-4.0-legalcode.txt`).
- Transformations: the word column of `SUBTLEX-CH-WF` in frequency order, converted from
  GB18030 to UTF-8 and gzip-compressed. The line number is `frequency_rank`; rank 1 is the
  most frequent word. The seed and the `0002_frequency_rank.sql` migration assign every
  word not on the list a rank after the last listed word (99,122).

## CC-CEDICT: `cedict_1_0_ts_utf-8_mdbg.txt.gz`

- Source: [MDBG CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict), downloaded 2026-12-14.
  `cedict_1_0_ts_utf-8_mdbg.txt.gz` is the unmodified download.
- Licence: CC BY-SA 4.0 (`CC-BY-SA-4.0-legalcode.txt`). The dictionary data and any adapted
  dictionary data must stay under CC BY-SA 4.0 with attribution to CC-CEDICT / MDBG.
- Used at seed time for lookups outside the HSK list, and for extra senses of HSK headwords.
