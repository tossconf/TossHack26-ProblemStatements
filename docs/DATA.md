# Data sources, preparation, and licenses

Dataset details and license labels were checked against the linked official
Hugging Face dataset pages. The original notebook's saved output records the
amounts listed below as measured source usage; those are notebook-recorded
measurements, not a fresh download or independent byte audit in this project.

| Source | Official dataset page | Source license shown on page | Role and target |
|---|---|---|---|
| ai4bharat/sangraha | [Dataset card](https://huggingface.co/datasets/ai4bharat/sangraha) and [Tamil verified files](https://huggingface.co/datasets/ai4bharat/sangraha/tree/main/verified/tam) | CC BY 4.0 | 700.0 MB recorded used amount for BPE training |
| ai4bharat/IndicCorpV2 | [Dataset card](https://huggingface.co/datasets/ai4bharat/IndicCorpV2) | CC0, as stated by the dataset card | 200.0 MB recorded used amount for BPE training |
| wikimedia/wikipedia, 20231101.ta | [Tamil snapshot files](https://huggingface.co/datasets/wikimedia/wikipedia/tree/main/20231101.ta) | CC BY-SA 3.0 and GFDL | 100.0 MB recorded used amount for BPE training |
| HuggingFaceFW/fineweb-2, `tam_Taml` test | [Dataset card](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) | ODC-By 1.0; the card also notes Common Crawl terms | 5 MB target for testing only; excluded from training |

The notebook's original acquisition cell staged 910 MB Sangraha, 260 MB
IndicCorpV2, and 130 MB Wikipedia inputs before later corpus selection. Its
saved output later records 700.0/200.0/100.0 MB from these sources and a
200 MB Unigram sample. The 200 MB sample is every fifth line of the cleaned
1,000 MB BPE corpus; it is not an independent source. The new downloader
defaults to the same 700/200/100 MB source amounts and 5 MB of FineWeb-2 test
data. Actual downloaded sizes in this new project: **pending**.
The copied local FineWeb test file is 5,002,858 bytes (5.003 decimal MB);
this is an observed on-disk size, not the size used to train any tokenizer.

## Cleaning and split policy

`scripts/build_corpus.py` normalizes whitespace to single spaces, applies NFC,
removes empty/short lines, excludes exact normalized test-line hashes, and
deduplicates across sources. The duplicate set is retained for the whole run;
it is never cleared. This fixes two defects in the original preparation
logic: test lines were hashed with whitespace stripping rather than collapse,
and the duplicate set was cleared after a size threshold.

The existing tokenizers were trained before these two fixes. The new code
does not retrain or alter their files. Reproducible corpus byte totals and
overlap counts for those prior models are **pending**.

The 200 MB Unigram corpus is every fifth line (line numbers 0, 5, 10, ...)
from the cleaned 1,000 MB BPE corpus, as documented in the internship
notebook. It is not a new random sample. The notebook's saved output records
the sample as 200 MB; the exact bytes of a newly prepared sample are **pending**.

FineWeb-2's test split is testing-only. Its line-level hashes are normalized
with the same whitespace-collapse and NFC procedure as training lines.
Sentence-level benchmark overlap checks in old saved results are distinct
from the exact-line training exclusion.
