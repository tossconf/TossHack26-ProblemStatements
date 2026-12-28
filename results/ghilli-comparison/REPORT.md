# Ghilli FineWeb comparison

- Documents: 2000 normalized, deduplicated local FineWeb test documents.
- Input file SHA-256: `d7d5bb66100f1543e8fc070ad0bc9b767686544548c6e509a2ee9f991d11dce0`.
- Normalized document-set SHA-256: `7c9743fa920025e23bb9f2669ddf8d2b2f068de4f4ed8422312c96379a48affb`.
- All listed local and Ghilli models were measured on this same document set.
- Ghilli tokenizers were loaded using `GhilliTokenizer` imported from the local source checkout; no package was installed.
- Sentence count and token-per-sentence use this project's shared sentence splitter.
- Unknown rate is unknown-token IDs divided by emitted token count. Cluster breaks use the original project definition: qualifying Tamil base/mark token boundaries divided by all eligible token boundaries.

| Tokenizer | Vocab | Tokens/word | Tokens/sentence | Tokens/character | Unknown % | Cluster breaks % | Lossless % |
|---|---:|---:|---:|---:|---:|---:|---:|
| tamil-bpe-16k | 16000 | 1.750794 | 18.507338 | 0.198278 | 0.000000 | 23.588387 | 100.000000 |
| tamil-bpe-32k | 32000 | 1.573445 | 16.609644 | 0.178193 | 0.000000 | 19.642272 | 100.000000 |
| tamil-bpe-64k | 64000 | 1.429169 | 15.071279 | 0.161854 | 0.000000 | 15.740486 | 100.000000 |
| tamil-unigram-16k | 16000 | 1.740279 | 18.146331 | 0.197087 | 0.005776 | 7.294401 | 99.950000 |
| tamil-unigram-16k-bytes | 16256 | 1.740581 | 18.149476 | 0.197121 | 0.000000 | 7.293084 | 100.000000 |
| tamil-unigram-32k | 32000 | 1.586755 | 16.545493 | 0.179701 | 0.006335 | 6.917779 | 99.950000 |
| tamil-unigram-32k-bytes | 32256 | 1.587056 | 16.548637 | 0.179735 | 0.000000 | 6.916400 | 100.000000 |
| tamil-unigram-64k | 64000 | 1.479271 | 15.424738 | 0.167528 | 0.006796 | 6.633642 | 99.950000 |
| tamil-unigram-64k-bytes | 64256 | 1.479573 | 15.427883 | 0.167562 | 0.000000 | 6.632214 | 100.000000 |
| ghilli-bpe-32k | 32000 | 1.629619 | 16.992453 | 0.184555 | 0.051817 | 3.678498 | 3.250000 |
| ghilli-bpe-48k | 48000 | 1.549540 | 16.157442 | 0.175486 | 0.054495 | 3.047781 | 4.050000 |
| ghilli-unigram-32k | 32000 | 1.650227 | 17.207338 | 0.186889 | 0.051170 | 7.681541 | 98.700000 |
| ghilli-unigram-48k | 48000 | 1.582191 | 16.497904 | 0.179184 | 0.053371 | 7.561963 | 98.700000 |
