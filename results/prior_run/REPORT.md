# Tamil tokenizer benchmark

- fineweb-test: 1977 documents, 23 removed for overlap
- news: 1477 documents, 523 removed for overlap
- code-mixed: 2000 documents, 0 removed for overlap
- translated: 1670 documents, 0 removed for overlap

Datasets are weighted equally. Speed depends on the machine. Blank cells do not apply to OpenAI encodings. Compare token counts together with lossless_pct.

| tokenizer | tokens_per_word | bytes_per_token | lossless_pct | encode_MB_per_sec | unk_pct | docs_with_unk_pct | cluster_break_pct | pulli_split_pct | inside_char_pct | tpw_low95 | tpw_high95 | file_MB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unigram-64k [200mb] | 1.739 | 13.488 | 99.437 | 1.210 | 0.031 | 0.563 | 4.496 | 0.475 | 0.000 | 1.731 | 1.747 | 5.085 |
| unigram-64k-bytes [200mb] | 1.744 | 13.482 | 100.000 | 1.195 | 0.000 | 0.000 | 4.496 | 0.475 | 0.236 | 1.736 | 1.753 | 5.101 |
| bpe-64k [1gb] | 1.747 | 14.036 | 100.000 | 1.644 | 0.000 | 0.000 | 11.076 | 1.009 | 0.303 | 1.738 | 1.757 | 8.901 |
| unigram-32k [200mb] | 1.907 | 12.629 | 99.437 | 1.343 | 0.027 | 0.563 | 4.769 | 0.341 | 0.000 | 1.899 | 1.917 | 2.500 |
| unigram-32k-bytes [200mb] | 1.913 | 12.624 | 100.000 | 1.346 | 0.000 | 0.000 | 4.769 | 0.341 | 0.207 | 1.903 | 1.923 | 2.516 |
| bpe-32k [1gb] | 1.934 | 12.781 | 100.000 | 1.702 | 0.000 | 0.000 | 14.028 | 1.248 | 0.325 | 1.924 | 1.945 | 4.229 |
| unigram-16k [200mb] | 2.115 | 11.524 | 99.437 | 1.490 | 0.024 | 0.563 | 5.177 | 0.219 | 0.000 | 2.105 | 2.126 | 1.215 |
| unigram-16k-bytes [200mb] | 2.120 | 11.520 | 100.000 | 1.463 | 0.000 | 0.000 | 5.177 | 0.219 | 0.180 | 2.109 | 2.132 | 1.231 |
| bpe-16k [1gb] | 2.167 | 11.424 | 100.000 | 1.729 | 0.000 | 0.000 | 17.352 | 1.548 | 0.344 | 2.155 | 2.180 | 1.985 |
| o200k_base | 2.791 | 6.845 | 100.000 | 7.381 |  |  |  |  |  | 2.779 | 2.802 |  |
| cl100k_base | 9.575 | 2.282 | 100.000 | 6.112 |  |  |  |  |  | 9.542 | 9.610 |  |
