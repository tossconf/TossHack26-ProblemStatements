# Benchmark report

## Prior saved run

The following values are copied from the notebook's saved `results/REPORT.md`
and retained under `results/prior_run/`. They describe the notebook run, not
a benchmark rerun in the new folder. The report lists FineWeb test, news,
code-mixed, and translated test data; 23, 523, 0, and 0 documents,
respectively, were removed by the saved overlap check. Data sources and
licensing are documented in [DATA.md](DATA.md).

| Tokenizer | Tokens/word | Lossless % | Encode MB/s | tokenizer JSON MB |
|---|---:|---:|---:|---:|
| unigram-64k (200 MB) | 1.739 | 99.437 | 1.210 | 5.085 |
| unigram-64k-bytes (200 MB) | 1.744 | 100.000 | 1.195 | 5.101 |
| bpe-64k (1 GB) | 1.747 | 100.000 | 1.644 | 8.901 |
| unigram-32k (200 MB) | 1.907 | 99.437 | 1.343 | 2.500 |
| unigram-32k-bytes (200 MB) | 1.913 | 100.000 | 1.346 | 2.516 |
| bpe-32k (1 GB) | 1.934 | 100.000 | 1.702 | 4.229 |
| unigram-16k (200 MB) | 2.115 | 99.437 | 1.490 | 1.215 |
| unigram-16k-bytes (200 MB) | 2.120 | 100.000 | 1.463 | 1.231 |
| bpe-16k (1 GB) | 2.167 | 100.000 | 1.729 | 1.985 |
| o200k_base | 2.791 | 100.000 | 7.381 | not applicable |
| cl100k_base | 9.575 | 100.000 | 6.112 | not applicable |

The notebook states datasets were weighted equally; its saved report rounds
metrics to three decimal places. BPE and Unigram training sizes are the
documented 1,000 MB corpus and 200 MB every-fifth-line sample, respectively.
They are not remeasured corpus sizes. Baseline speed is faster in this saved
run; throughput is machine- and implementation-dependent.
The historical `results/prior_run/custom_strings.txt` retains its original
`[REDACTED_EMAIL]` output and counts. `data/custom_strings.txt` restores
`test@example.com`, a placeholder, and the fresh run below records its current
token counts. The source notebook and original source project were left unchanged.

## Per-dataset prior results

These token-per-word values are from `results/prior_run/by_dataset.csv`.
They are saved notebook results, not a new four-dataset rerun. BPE 64k leads
on FineWeb, news, and translated data among the Tamil-trained tokenizers;
byte-fallback Unigram 64k leads on code-mixed data and the four-dataset
equal-weight average among 100%-lossless Tamil-trained tokenizers. The
non-byte Unigram 64k has a lower raw average (1.7387), but only 99.437%
lossless overall.

| Dataset | BPE 64k | Unigram 64k bytes | cl100k_base | o200k_base | Best Tamil-trained |
|---|---:|---:|---:|---:|---|
| FineWeb test | 1.426634 | 1.477241 | 11.762360 | 3.061517 | BPE 64k |
| News | 1.287323 | 1.368270 | 12.260384 | 3.047951 | BPE 64k |
| Code-mixed | 2.882499 | 2.685719 | 2.205003 | 1.989924 | Unigram 64k bytes |
| Translated | 1.391393 | 1.445448 | 12.070854 | 3.062906 | BPE 64k |
| Four-dataset equal-weight mean | 1.746962 | 1.744170 | — | — | Unigram 64k bytes* |

*Among tokenizers with 100% saved lossless rate. The reference tokenizers
have fewer tokens per word than every Tamil tokenizer on code-mixed data:
`o200k_base` is 1.989924, while the lowest Tamil-tokenizer result is 2.664292
(non-byte Unigram 64k). The labeled best-Tamil column compares Tamil models
only.

## Current benchmark script

`scripts/benchmark.py` supports an explicit output directory, reports
tokens/word, tokens/sentence, tokens/character, bytes/token, lossless
percentage, encoding throughput, unknown-token percentage, documents with
unknown tokens, cluster-break percentage, and pulli-split percentage.
Encoding explicitly excludes added special tokens for Hugging Face
tokenizers; tiktoken references use ordinary encoding.
Unknown-token percentage is unknown IDs among emitted model tokens; cluster
break percentage uses the original notebook's denominator: all token
boundaries with non-empty offsets, excluding standalone `▁` tokens. Its
numerator counts qualifying boundaries where a Tamil base is followed by a
mark across the boundary (and not an overlapping offset). The prior 3.007%
calculation divided only by Tamil base-plus-mark opportunities, so it was a
different ratio and was not comparable. The script now matches the original
definition. It can run with no local tokenizer folders using `cl100k_base`
and `o200k_base`.
The Ghilli comparison is now saved in
[`results/ghilli-comparison/REPORT.md`](../results/ghilli-comparison/REPORT.md)
and [`by_dataset.csv`](../results/ghilli-comparison/by_dataset.csv). It used
the first 2,000 normalized, deduplicated local FineWeb test documents for
all 9 local tokenizers and Ghilli's BPE/Unigram 32k and 48k models. The
normalized document-set SHA-256 is recorded in `run.json`. Ghilli models
were loaded through `GhilliTokenizer` from the external source checkout;
the package was not installed. This project's target vocabularies are
16k/32k/64k; Ghilli provides 16k/32k/48k, so 48k is not a same-size match.
The Llama 3 comparison is measured using tokenizer files from the
[NousResearch/Meta-Llama-3-8B community copy](https://huggingface.co/NousResearch/Meta-Llama-3-8B),
not Meta's official repository. Only `tokenizer.json` and
`tokenizer_config.json` were downloaded outside the project; no model weights
or packages were downloaded. Since the saved four-dataset source documents
are unavailable locally, it uses the fallback of the same 2,000 local
FineWeb documents (4,770 sentences). Added special tokens were disabled.
Results are in [`results/llama-comparison/REPORT.md`](../results/llama-comparison/REPORT.md).

| Model | Tokens/word | Tokens/sentence | Tokens/character | Lossless % |
|---|---:|---:|---:|---:|
| NousResearch/Meta-Llama-3-8B (community copy) | 11.779967 | 122.822642 | 1.334086 | 100.00 |

### Unigram comparison

| Model | Vocabulary | Tokens/word | Tokens/sentence | Tokens/character | Unknown % | Cluster breaks % | Lossless % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local Unigram | 32k | 1.586755 | 16.545493 | 0.179701 | 0.006335 | 6.917779 | 99.95 |
| Ghilli Unigram | 32k | 1.650227 | 17.207338 | 0.186889 | 0.051170 | 7.681541 | 98.70 |
| Local Unigram | 64k | 1.479573 | 15.427883 | 0.167562 | 0.000000 | 6.632214 | 100.00 |
| Ghilli Unigram | 48k | 1.582191 | 16.497904 | 0.179184 | 0.053371 | 7.561963 | 98.70 |

The 32k comparison matches vocabulary sizes. Ghilli has 48k while the
largest local Unigram has 64k, a 16k vocabulary-size difference; that
comparison is not size matched.

Ghilli BPE's JSON models have no decoder, and its whitespace pre-tokenizer
does not preserve spaces in token IDs. The resulting token counts are not
directly comparable to tokenizers that preserve spacing, and its package
decode round-trip results (3.25% lossless at 32k; 4.05% at 48k) reflect that
limitation. BPE measurements remain in the raw comparison CSV but are not
used for the meaningful comparison above. Ghilli's training corpus is
Samanantar; see [GHILLI.md](GHILLI.md) for method and caveats.

The corrected rerun is saved in `results/cluster-definition-restored/`. It
used the first 2,000 local FineWeb test documents and includes unknown-token
and cluster-break metrics.

| Tokenizer | Tokens/word | Lossless % | Unknown tokens % | Cluster breaks % | Pulli splits % | Encode MB/s |
|---|---:|---:|---:|---:|---:|---:|
| tamil-unigram-64k-bytes | 1.480 | 100.00 | 0.000 | 6.632 | 0.666 | 1.083 |
| cl100k_base | 11.782 | 100.00 | n/a | n/a | n/a | 3.340 |
| o200k_base | 3.065 | 100.00 | n/a | n/a | n/a | 6.199 |

The historical packaging check used the first 2,000 local FineWeb test
documents (4,770 sentences) and all nine copied tokenizers plus both
tiktoken baselines. Its generated output was archived outside this project
tree during PR cleanup. This was a one-dataset smoke benchmark, not a rerun
of the full four-dataset prior benchmark.
The prior saved notebook run reported 6.596% for `unigram-64k-bytes` on
FineWeb using this same original definition. The rerun's 6.632% is close but
not identical. Restoring the original calculation explains the main change
from 3.007%; the remaining 0.036 percentage-point gap versus the saved
6.596% cannot be attributed conclusively because the notebook's exact input
selection and runtime/tokenizer path are not fully reproducible from the
copied artifacts.

| Tokenizer | Tokens/word | Tokens/sentence | Tokens/character | Lossless % | Encode MB/s |
|---|---:|---:|---:|---:|---:|
| tamil-bpe-16k | 1.751 | 18.507 | 0.1983 | 100.00 | 0.575 |
| tamil-bpe-32k | 1.573 | 16.610 | 0.1782 | 100.00 | 0.524 |
| tamil-bpe-64k | 1.429 | 15.071 | 0.1619 | 100.00 | 0.825 |
| tamil-unigram-16k | 1.740 | 18.146 | 0.1971 | 99.95 | 0.724 |
| tamil-unigram-16k-bytes | 1.741 | 18.149 | 0.1971 | 100.00 | 0.797 |
| tamil-unigram-32k | 1.587 | 16.545 | 0.1797 | 99.95 | 0.645 |
| tamil-unigram-32k-bytes | 1.587 | 16.549 | 0.1797 | 100.00 | 0.713 |
| tamil-unigram-64k | 1.479 | 15.425 | 0.1675 | 99.95 | 0.557 |
| tamil-unigram-64k-bytes | 1.480 | 15.428 | 0.1676 | 100.00 | 0.766 |
| cl100k_base | 11.782 | 122.839 | 1.3343 | 100.00 | 2.813 |
| o200k_base | 3.065 | 32.338 | 0.3472 | 100.00 | 4.831 |

These are measurements from this local run, not portable speed guarantees.
The default is `tamil-unigram-64k-bytes`: its saved four-dataset average
(1.744 tokens/word) is almost the same as BPE 64k (1.747). The main reason
for selecting Unigram is its lower cluster-break percentage on local
FineWeb, 6.6% versus 15.7%; BPE 64k uses fewer tokens per word on FineWeb,
news, and translated text.
The prior saved report is a different run and uses four datasets. Training
overlap for the packaging check was not verified because training corpora
are absent. The Llama comparison is a separate local FineWeb run recorded
under `results/llama-comparison/`. There is no
controlled hardware record, and the copied tokenizers predate the cleaning
fixes, so the results do not demonstrate the fixed pipeline's output.

## Round-trip and library tests

The round-trip suite checks Tamil, mixed English, emoji, line breaks,
repeated leading spaces, literal `▁`, sentinel collisions, and decomposed
Unicode. Every supported model/input pair asserts exact equality. Known
limits are tested as normal assertions: all six Unigram models decode two
leading spaces as one; the three non-byte Unigram models decode
`literal ▁ marker` as `literal   marker` and the sentinel-plus-marker probe
as `prefix    suffix`. The wrapper escapes the marker for byte-fallback
Unigram models; tokenizer JSON is unchanged. Full suite:
**86 passed** (86 tests; no expected failures).

## Limits

- The Unigram models used 200 MB rather than the BPE 1,000 MB corpus.
- Existing model speed is lower than the two saved tiktoken reference speeds
  for this prior run; speeds are not directly portable across machines.
- The Ghilli comparison uses supplied model artifacts and local test text;
  results do not establish training-corpus equivalence. Ghilli BPE has no
  decoder and its token IDs do not preserve spaces, so its counts are not
  directly comparable; the documented comparison focuses on Ghilli Unigram.
- The Llama tokenizer files came from a NousResearch community copy rather
  than Meta's official repository; only tokenizer files were used, not model
  weights.
- The new copied folder includes no training corpus, so training overlap and
  data volume cannot be independently rechecked.
- Direct Unigram tokenizer use cannot distinguish zero leading spaces from
  one when both produce identical token IDs; a decoder cannot restore missing
  information from those IDs.
- `o200k_base` also uses fewer tokens per word than every Tamil tokenizer in
  this project on code-mixed data: 1.9899 versus the lowest Tamil tokenizer
  result, 2.6643 for non-byte Unigram 64k, in the saved four-dataset run.
- Licensing of each dataset remains separate from the Apache-2.0 license
  selected for this project's code; see [DATA.md](DATA.md).
