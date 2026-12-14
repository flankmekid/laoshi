# SUBTLEX-CH word frequencies

- Source: Cai, Q., & Brysbaert, M. (2010). *SUBTLEX-CH: Chinese Word and Character
  Frequencies Based on Film Subtitles*. PLOS ONE, 5(6), e10729.
  https://doi.org/10.1371/journal.pone.0010729
- Dataset: the PLOS ONE supporting-information archive `Files_S1.zip` (the `SUBTLEX-CH-WF`
  file), as published on PLOS Figshare:
  https://plos.figshare.com/articles/dataset/SUBTLEX_CH_Chinese_Word_and_Character_Frequencies_Based_on_Film_Subtitles/143218
- Licence: CC BY 4.0 (`CC-BY-4.0-legalcode.txt`). The Figshare record lists CC BY 4.0 for
  the dataset and the PLOS ONE article is published under CC BY 4.0.
- Attribution: "SUBTLEX-CH word frequencies: Cai, Q., & Brysbaert, M. (2010).
  SUBTLEX-CH: Chinese Word and Character Frequencies Based on Film Subtitles.
  PLOS ONE 5(6), e10729. CC BY 4.0."
- Transformations in `subtlex_ch_words.txt.gz`:
  - The word column only, in the original frequency-descending order.
  - The original file is GB18030-encoded; this extract is UTF-8, gzip-compressed, one
    word per line.
  - The line number is the frequency rank (line 1 = most frequent).
  - Row counts, contextual diversity, and part-of-speech columns are not included.
