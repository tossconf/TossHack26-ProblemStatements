"""Compare local Tamil tokenizers with Ghilli models on the same FineWeb input."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tokenizers import Tokenizer

from scripts.benchmark import EncodingAdapter, measure, read_lines, sentences

METRICS = (
    "tokens_per_word",
    "tokens_per_sentence",
    "tokens_per_character",
    "unk_pct",
    "cluster_break_pct",
    "lossless_pct",
)


def load_ghilli_adapters(repo: Path) -> list[tuple[EncodingAdapter, int]]:
    repo = repo.resolve()
    sys.path.insert(0, str(repo))
    try:
        from ghilli import GhilliTokenizer
    except ImportError as error:
        raise RuntimeError(
            f"Could not import Ghilli from the source checkout at {repo}; "
            "no package was installed."
        ) from error

    adapters = []
    for algorithm in ("bpe", "unigram"):
        for size in (32, 48):
            name = f"ghilli-{algorithm}-{size}k"
            model_path = (
                repo
                / "data"
                / "weights"
                / "ta"
                / f"ghilli-ta-{algorithm}-{size}k.json"
            )
            if not model_path.is_file():
                raise FileNotFoundError(f"Ghilli model file is missing: {model_path}")
            ghilli = GhilliTokenizer(str(model_path))
            unknown_ids = ghilli.encode("<unk>").ids
            if len(unknown_ids) != 1:
                raise ValueError(f"{name} did not encode <unk> as one token.")
            adapter = EncodingAdapter(
                name,
                None,
                None,
                custom_encode=lambda text, tokenizer=ghilli: tokenizer.encode(text).ids,
                custom_decode=ghilli.decode,
                metric_encoder=ghilli.encode,
                unk_token_id=unknown_ids[0],
            )
            adapters.append((adapter, ghilli.vocab_size))
    return adapters


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ghilli-repo", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--max-docs", type=int, default=2_000)
    args = parser.parse_args()
    if args.max_docs < 1:
        parser.error("--max-docs must be positive.")

    root = args.root.resolve()
    output_dir = args.output_dir or root / "results" / "ghilli-comparison"
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=False)

    input_path = root / "data" / "test_fineweb.txt"
    if not input_path.is_file():
        raise FileNotFoundError(f"FineWeb test data not found: {input_path}")
    docs = read_lines(input_path, args.max_docs)
    if not docs:
        raise ValueError(f"No benchmark documents found in {input_path}")

    models: list[tuple[EncodingAdapter, int]] = []
    for tokenizer_dir in sorted((root / "tokenizers").glob("tamil-*")):
        model_path = tokenizer_dir / "tokenizer.json"
        if model_path.is_file():
            tokenizer = Tokenizer.from_file(str(model_path))
            models.append(
                (
                    EncodingAdapter(tokenizer_dir.name, tokenizer, None, tokenizer),
                    tokenizer.get_vocab_size(),
                )
            )
    models.extend(load_ghilli_adapters(args.ghilli_repo))

    rows: list[dict[str, Any]] = []
    for adapter, vocab_size in models:
        rows.append(
            {
                "dataset": "fineweb-test",
                "tokenizer": adapter.name,
                "vocab_size": vocab_size,
                **measure(adapter, docs),
            }
        )

    fields = ["dataset", "tokenizer", "vocab_size", *rows[0].keys()]
    # Keep one copy of the identifying fields in the CSV header.
    fields = list(dict.fromkeys(fields))
    for row in rows:
        for metric in METRICS:
            if metric not in row:
                raise RuntimeError(
                    f"Missing requested metric {metric} for {row['tokenizer']}"
                )
    with (output_dir / "by_dataset.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    fingerprint = hashlib.sha256("\n".join(docs).encode("utf-8")).hexdigest()
    run = {
        "input": str(input_path),
        "output_dir": str(output_dir),
        "document_count": len(docs),
        "sentence_count": sum(len(sentences(doc)) for doc in docs),
        "normalized_documents_sha256": fingerprint,
        "ghilli_checkout": str(args.ghilli_repo.resolve()),
        "package_loaded_from_source_checkout": True,
        "package_installed": False,
        "results": rows,
    }
    (output_dir / "run.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    table_header = "| Tokenizer | Vocab | Tokens/word | Tokens/sentence | Tokens/character | Unknown % | Cluster breaks % | Lossless % |"
    table_divider = "|---|---:|---:|---:|---:|---:|---:|---:|"
    table_rows = [
        "| "
        + " | ".join(
            [
                row["tokenizer"],
                str(row["vocab_size"]),
                *(f"{row[key]:.6f}" for key in METRICS),
            ]
        )
        + " |"
        for row in rows
    ]
    report = (
        "# Ghilli FineWeb comparison\n\n"
        f"- Documents: {len(docs)} normalized, deduplicated local FineWeb test documents.\n"
        f"- Input file SHA-256: `{hashlib.sha256(input_path.read_bytes()).hexdigest()}`.\n"
        f"- Normalized document-set SHA-256: `{fingerprint}`.\n"
        "- All listed local and Ghilli models were measured on this same document set.\n"
        "- Ghilli tokenizers were loaded using `GhilliTokenizer` imported from the local source checkout; no package was installed.\n"
        "- Sentence count and token-per-sentence use this project's shared sentence splitter.\n"
        "- Unknown rate is unknown-token IDs divided by emitted token count. Cluster breaks use the original project definition: qualifying Tamil base/mark token boundaries divided by all eligible token boundaries.\n\n"
        + table_header
        + "\n"
        + table_divider
        + "\n"
        + "\n".join(table_rows)
        + "\n"
    )
    (output_dir / "REPORT.md").write_text(report, encoding="utf-8")
    print(f"Saved Ghilli comparison for {len(docs)} documents to {output_dir}")


if __name__ == "__main__":
    main()
