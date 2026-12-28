<<<<<<< HEAD
# Tamil BPE and Unigram Tokenizers

Local project packaging the existing Tamil BPE and Unigram tokenizer artifacts,
their training utilities, and benchmark outputs. No tokenizer in this project
was retrained while creating this folder.

The default is `tamil-unigram-64k-bytes`. On the saved four-dataset run,
Unigram 64k bytes and BPE 64k have almost the same average tokens per word:
1.744 and 1.747, respectively. Unigram was chosen mainly for fewer Tamil
cluster breaks: 6.6% versus 15.7% for BPE 64k on the local FineWeb run.
BPE 64k uses fewer tokens per word on FineWeb, news, and translated text.
These are separate benchmark scopes; see `docs/BENCHMARK_REPORT.md`.
The Llama 3 tokenizer comparison uses files from the NousResearch community
copy, not Meta's official repository; results are in
`results/llama-comparison/`.

## Corpus sizes and lineage

- BPE training corpus: 1,000 MB target, composed from up to 700 MB Sangraha,
  200 MB IndicCorpV2, and 100 MB Tamil Wikipedia source text after cleaning
  and exclusions.
- Unigram training corpus: 200 MB, made by retaining every fifth line of the
  cleaned 1,000 MB BPE corpus. It is not a separate 200 MB random sample.
- FineWeb-2 Tamil test data: 5 MB target; testing only, excluded from training.
- The notebook's saved output records measured source usage of 700.0 MB
  Sangraha, 200.0 MB IndicCorpV2, and 100.0 MB Wikipedia. Its measured
  200 MB Unigram sample is every fifth line of the cleaned 1,000 MB BPE
  corpus. These are notebook-recorded amounts, not a fresh local byte audit.

The [Kaggle training notebook](notebooks/kaggle_training.ipynb) is what
actually ran to train the included tokenizers. The local data preparation
and training scripts are converted versions and differ from the notebook in
settings and logic; they have not been run end to end. The existing
tokenizers were trained before the test-line hashing and duplicate-set fixes
in the local corpus builder. Rebuilds are not performed automatically.

## Install and use

```powershell
python -m pip install -e .
python -m tamil_tokenizer tokenizers\tamil-unigram-64k-bytes "வணக்கம், தமிழ்!"
```

For code you can call directly:

```python
from tamil_tokenizer import load_tokenizer

tokenizer = load_tokenizer("tokenizers/tamil-unigram-64k-bytes")
ids = tokenizer.encode("வணக்கம்")
print(tokenizer.count_tokens("வணக்கம்"))
print(tokenizer.decode(ids))
```

## Project workflows

All commands use explicit local paths. Downloading source data requires
internet access and is not run as part of tests. To get the 5 MB target
FineWeb-2 Tamil test file (`data\test_fineweb.txt`), run the downloader below;
it also downloads the configured training source files.

```powershell
python scripts\download_data.py --data-dir data
python scripts\build_corpus.py --data-dir data --output-dir data\processed
python scripts\train_bpe.py --corpus data\processed\train_clean_1gb.txt --output-dir tokenizers\new-bpe-32k --vocab-size 32000
python scripts\train_unigram.py --corpus data\processed\train_sample_200mb.txt --output-dir tokenizers\new-unigram-32k --vocab-size 32000
python scripts\add_byte_fallback.py --root tokenizers
python scripts\benchmark.py --root . --output-dir results\new-run
```

The training commands are examples only. They were not run while preparing
this folder. The original copied tokenizer files are not meant to be
overwritten; training refuses an existing output directory.

`scripts/publish_hf.py` is provided for a future, explicitly authorized
release. It was not run. This project performs no Git/GitHub actions and no
uploads.

See `docs/DATA.md`, `docs/GHILLI.md`, `docs/BENCHMARK_REPORT.md`, and
`docs/MODEL_CARD.md` for dataset provenance, comparison details, and limits.
The library escapes literal `▁` for byte-fallback Metaspace models so it
round-trips; for `literal ▁ marker`, this adds 3 tokens versus direct raw
tokenizer encoding. Non-byte Unigram models decode `literal ▁ marker` as
`literal   marker`; all Unigram models decode two leading spaces as one.
The wrapper does not repair that repeated-leading-space loss.
=======
# TossHack26-ProblemStatements
>>>>>>> origin/main
