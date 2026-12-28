# Tamil BPE and Unigram tokenizers

## Summary

This project packages existing Tamil-focused BPE and Unigram tokenizer
folders and local tools for inference and evaluation. Intended use is
tokenization experiments for Tamil, code-mixed Tamil/English, and research
benchmarking. The artifacts were copied; they were not retrained or modified
as part of this project setup. The recommended/default tokenizer is
`tamil-unigram-64k-bytes` (64k vocabulary, trained on the 200 MB Unigram
sample).

## Training data and settings

- BPE: 1,000 MB target cleaned corpus, up to 700 MB Sangraha, 200 MB
  IndicCorpV2, and 100 MB Tamil Wikipedia source portions.
- Unigram: 200 MB target derived by retaining every fifth line of the
  cleaned 1,000 MB BPE corpus.
- The notebook's saved output records measured usage of 700.0 MB Sangraha,
  200.0 MB IndicCorpV2, 100.0 MB Wikipedia, and a 200 MB Unigram sample.
  These are recorded notebook results, not a new local byte audit.
- BPE vocabularies: 16k, 32k, and 64k; recorded minimum frequency 10.
- Unigram vocabularies: 16k, 32k, and 64k; recorded shrinking factor 0.75,
  two sub-iterations, and maximum piece length 16.
- Three additional Unigram folders use byte fallback. Their model metadata
  was absent in the source; added metadata marks unknown settings as pending.
- Training time, hardware, exact data bytes used, and random seeds: **pending**.

## Data and licenses

The dataset pages list Sangraha as CC BY 4.0, IndicCorpV2 as CC0, Wikipedia
20231101.ta as CC BY-SA 3.0 and GFDL, and FineWeb-2 as ODC-By 1.0. FineWeb-2
test data is reserved for evaluation. Dataset terms and attribution
obligations remain applicable; see [DATA.md](DATA.md) for links and details.
These dataset licenses do not become Apache-2.0 merely because project source
code is licensed under Apache-2.0.

## Evaluation

The prior saved benchmark compares the existing models to `cl100k_base` and
`o200k_base`. The saved summary is in
[BENCHMARK_REPORT.md](BENCHMARK_REPORT.md), with full prior CSVs and custom
tokenization output in `results/prior_run/`. The Ghilli comparison is
measured on the same first 2,000 local FineWeb documents and is summarized
below. The Llama 3 comparison is also measured on those documents using
tokenizer files from NousResearch/Meta-Llama-3-8B, a community copy and not
Meta's official repository. The files are kept outside this project; results
are in `results/llama-comparison/`.

The default is `tamil-unigram-64k-bytes`. On the saved four-dataset run,
Unigram 64k bytes and BPE 64k have almost the same average tokens per word:
1.744 and 1.747, respectively. Unigram was chosen mainly for fewer Tamil
cluster breaks (6.6% versus 15.7% for BPE 64k on local FineWeb). BPE 64k
uses fewer tokens per word on FineWeb, news, and translated text.
These are separate benchmark scopes; see [BENCHMARK_REPORT.md](BENCHMARK_REPORT.md).

On the same local FineWeb documents, the Ghilli Unigram measurements are:

| Model | Vocabulary | Tokens/word | Tokens/sentence | Tokens/character | Unknown % | Cluster breaks % | Lossless % |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local Unigram | 32k | 1.586755 | 16.545493 | 0.179701 | 0.006335 | 6.917779 | 99.95 |
| Ghilli Unigram | 32k | 1.650227 | 17.207338 | 0.186889 | 0.051170 | 7.681541 | 98.70 |
| Local Unigram | 64k | 1.479573 | 15.427883 | 0.167562 | 0.000000 | 6.632214 | 100.00 |
| Ghilli Unigram | 48k | 1.582191 | 16.497904 | 0.179184 | 0.053371 | 7.561963 | 98.70 |

Ghilli provides 32k and 48k Unigram models; this project provides 16k, 32k,
and 64k. The 32k comparison matches vocabulary size; Ghilli 48k has 16k
fewer vocabulary entries than local 64k. Ghilli BPE has no decoder and does
not preserve spaces in its token IDs, so its counts are not directly
comparable to spacing-preserving models. The comparison focuses on Ghilli
Unigram; see [GHILLI.md](GHILLI.md).

On the same FineWeb documents, the NousResearch/Meta-Llama-3-8B community
copy measured 11.779967 tokens/word, 122.822642 tokens/sentence,
1.334086 tokens/character, and 100.00% lossless decoding. Its tokenizer
files were loaded locally without added special tokens; this comparison does
not use Meta's official repository or model weights.

## Limitations

Unigram uses a smaller 200 MB sample than BPE's 1,000 MB training corpus.
The saved run measured slower encoding throughput than the tiktoken
baselines, though runtime depends on machine and implementation. The training
corpora and Ghilli/Llama tokenizer files are not included. Saved tokenizer
files were created before the corrected test whitespace hashing and
non-clearing deduplication logic. Round-trip behavior can vary by tokenizer
and input, including whitespace and Unicode normalization; see the test
results rather than assuming losslessness. Only the `tamil_tokenizer`
library wrapper escapes literal `▁` for byte-fallback Unigram models, at a
3-token increase for the tested `literal ▁ marker` string versus raw
encoding; the tokenizer files remain unchanged. Loading the tokenizer
directly through Transformers does not apply this wrapper fix. Repeated
leading spaces remain a known loss: all six Unigram models decode two
leading spaces as one, while trailing spaces in the tested string remain
intact. Non-byte Unigram models decode `literal ▁ marker` as
`literal   marker`; for the tested sentinel-plus-marker string they decode
`prefix    suffix`. On a copied model, `"Tamil"` and `" Tamil"` also
produced the same token IDs. Changing only the decoder to
`prepend_scheme="never"` retained token counts but added a leading space to
ordinary no-leading text. The wrapper does not change the model files.

## Intended use and safety

This is a research/internship artifact, not a general-purpose language model.
It does not generate language or determine the truth of input text. Do not
assume corpus text is free of third-party rights or personally identifying
content. Validate licenses and data provenance before redistribution.
