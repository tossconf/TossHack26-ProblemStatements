# Llama tokenizer comparison

- Status: **measured** using tokenizer files from the
  [NousResearch/Meta-Llama-3-8B community copy](https://huggingface.co/NousResearch/Meta-Llama-3-8B),
  not Meta's official repository.
- Only `tokenizer.json` and `tokenizer_config.json` were downloaded to
  `C:\work\llama3-tokenizer`, outside the project. No model weights or
  packages were downloaded or installed.
- The downloaded files match the cached repository Git blob IDs:
  tokenizer.json `b197f72effb9d5ed16ee0f5663e11e4cfac2ba62`;
  tokenizer_config.json `72193e9eb5cb6126087980deffb4930ec27a72a9`.
- Dataset selection: the saved four-dataset source documents are unavailable
  in this project, so the comparison uses the fallback scope of the first
  2,000 local FineWeb documents (4,770 sentences).
- All five rows were measured in one run using the same documents.
  Hugging Face tokenizer special tokens were excluded.

| Tokenizer | Tokens/word | Tokens/sentence | Tokens/character | Lossless % | Status |
|---|---:|---:|---:|---:|---|
| tamil-unigram-64k-bytes | 1.479573 | 15.427883 | 0.167562 | 100.00 | measured |
| tamil-bpe-64k | 1.429169 | 15.071279 | 0.161854 | 100.00 | measured |
| cl100k_base | 11.781575 | 122.839413 | 1.334268 | 100.00 | measured |
| o200k_base | 3.065463 | 32.337736 | 0.347165 | 100.00 | measured |
| NousResearch/Meta-Llama-3-8B (community copy) | 11.779967 | 122.822642 | 1.334086 | 100.00 | measured |

CSV: [`by_dataset.csv`](by_dataset.csv). The full baseline output is in
[`community-run/by_dataset.csv`](community-run/by_dataset.csv). Older
baseline-only outputs were archived outside this project tree during PR cleanup.
Ghilli results are available separately in
[`../ghilli-comparison/REPORT.md`](../ghilli-comparison/REPORT.md).
