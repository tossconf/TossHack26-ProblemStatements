# Ghilli tokenizer notes

Reference: [ghilli-tokenizer](https://github.com/manoj-makkuboy/ghilli-tokenizer).
The public repository ZIP was downloaded to `C:\work\ghilli` and unpacked
outside this project. The installed Python environment was not changed.

## Documented corpus and method

The project documentation/config identifies `ai4bharat/samanantar` as the
Tamil training corpus. It describes extracting 5.26 million Tamil sentences,
then applying NFC normalization, whitespace cleaning,
a script-ratio filter, and deduplication to produce 4.99 million cleaned
sentences. It reports extracting 5,142 unique Tamil grapheme clusters.

The central design is grapheme-aware segmentation: whitespace pre-tokenizing
avoids GPT-2-style regex splitting, Tamil grapheme clusters are atomic units,
and the extracted graphemes seed the initial alphabet. The docs say this
prevents vowel modifiers from being detached from consonants. BPE and Unigram
are both documented, with 16k, 32k, and 48k vocabulary sizes.

The downloaded repository includes BPE and Unigram model files at 16k, 32k,
and 48k vocabulary sizes. This project's target sizes are 16k, 32k, and 64k,
so only 32k is a direct target-size match; 48k has no same-sized local model.

## Measured FineWeb comparison

The results below are measured on the same first 2,000 normalized,
deduplicated local FineWeb test documents (4,770 sentences). Ghilli models
were loaded through `GhilliTokenizer` imported from the downloaded source
checkout, without installing its package. The full comparison, including
every local tokenizer and document-set fingerprints, is in
[`results/ghilli-comparison/REPORT.md`](../results/ghilli-comparison/REPORT.md)
and [`by_dataset.csv`](../results/ghilli-comparison/by_dataset.csv).

Reproduce the run without installing Ghilli:

```powershell
python scripts\compare_ghilli.py --root . --ghilli-repo C:\work\ghilli\ghilli-tokenizer-main --output-dir results\ghilli-comparison --max-docs 2000
```

### Unigram comparison

| Model | Vocabulary | Tokens/word | Tokens/sentence | Tokens/character | Unknown % | Cluster breaks % | Lossless % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local Unigram | 32k | 1.586755 | 16.545493 | 0.179701 | 0.006335 | 6.917779 | 99.95 |
| Ghilli Unigram | 32k | 1.650227 | 17.207338 | 0.186889 | 0.051170 | 7.681541 | 98.70 |
| Local Unigram | 64k | 1.479573 | 15.427883 | 0.167562 | 0.000000 | 6.632214 | 100.00 |
| Ghilli Unigram | 48k | 1.582191 | 16.497904 | 0.179184 | 0.053371 | 7.561963 | 98.70 |

Ghilli provides 32k and 48k Unigram models while this project has 16k, 32k,
and 64k. The 32k rows are vocabulary-size matched. Comparing Ghilli 48k to
local 64k is not size matched: the local model has 16k more vocabulary
entries.

### Ghilli BPE measurement caveat

The Ghilli BPE model JSON files have no decoder configured. Its whitespace
pre-tokenizer also does not retain whitespace in token IDs, so decoding
cannot reproduce the original spacing. Thus its measured BPE token counts
are not directly comparable to tokenizers that retain spacing; its low
exact-lossless rates (3.25% at 32k and 4.05% at 48k) also reflect that
round-trip limitation. The BPE metrics remain in the raw CSV as recorded,
but comparisons here focus on Ghilli Unigram.

## Comparison cautions

The corpus, filtering policy, tokenizer implementation, and training sizes
differ from this project's setup. Here both systems were evaluated on the
same FineWeb documents and with the same project metric definitions; this
does not make their training data or corpus sizes equivalent. This project's
BPE used a 1,000 MB corpus, while its Unigram used 200 MB, every fifth line
of the cleaned BPE corpus.
