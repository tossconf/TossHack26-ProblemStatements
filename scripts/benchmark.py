"""Benchmark local tokenizers and tiktoken baselines without requiring local models."""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

import tiktoken
from tokenizers import Tokenizer as HFTokenizer

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
TAMIL = re.compile(r"[\u0B80-\u0BFF]")
MARK = re.compile(r"[\u0B82\u0BBE-\u0BCD\u0BD7]")
PULLI = "\u0BCD"


class EncodingAdapter:
    def __init__(
        self,
        name: str,
        encoder: Any,
        decoder: Any,
        hf_tokenizer: Any = None,
        custom_encode: Any = None,
        custom_decode: Any = None,
        metric_encoder: Any = None,
        unk_token_id: int | None = None,
    ):
        self.name = name
        self.encoder = encoder
        self.decoder = decoder
        self.hf_tokenizer = hf_tokenizer
        self.custom_encode = custom_encode
        self.custom_decode = custom_decode
        self.metric_encoder = metric_encoder
        self.unk_token_id = unk_token_id

    def encode(self, text: str) -> list[int]:
        if self.custom_encode is not None:
            return list(self.custom_encode(text))
        if self.hf_tokenizer is not None:
            if isinstance(self.hf_tokenizer, HFTokenizer):
                return list(self.hf_tokenizer.encode(text, add_special_tokens=False).ids)
            return list(self.hf_tokenizer.encode(text, add_special_tokens=False))
        return list(self.encoder.encode_ordinary(text))

    def decode(self, ids: list[int]) -> str:
        if self.custom_decode is not None:
            return str(self.custom_decode(ids))
        if self.hf_tokenizer is not None:
            return self.hf_tokenizer.decode(ids, skip_special_tokens=True)
        return self.decoder.decode(ids)


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def read_lines(path: Path, limit: int) -> list[str]:
    with path.open(encoding="utf-8") as file:
        values = [clean(line) for line in file if line.strip()]
    return list(dict.fromkeys(value for value in values if value))[:limit]


def load_tokenizers(root: Path, ghilli_path: Path | None, llama_path: Path | None) -> list[EncodingAdapter]:
    tokenizers: list[EncodingAdapter] = []
    for path in sorted((root / "tokenizers").glob("tamil-*")):
        if path.is_dir() and (path / "tokenizer.json").is_file():
            hf_tokenizer = HFTokenizer.from_file(str(path / "tokenizer.json"))
            tokenizers.append(EncodingAdapter(path.name, hf_tokenizer, None, hf_tokenizer))

    for name in ("cl100k_base", "o200k_base"):
        encoding = tiktoken.get_encoding(name)
        tokenizers.append(EncodingAdapter(name, encoding, encoding))

    if ghilli_path is not None:
        if not ghilli_path.is_file():
            raise FileNotFoundError(f"Ghilli tokenizer file not found: {ghilli_path}")
        try:
            from ghilli import GhilliTokenizer
        except ImportError as error:
            raise RuntimeError("Ghilli comparison requested; install the ghilli package first.") from error
        ghilli = GhilliTokenizer(str(ghilli_path))
        tokenizers.append(
            EncodingAdapter(
                "ghilli",
                None,
                None,
                custom_encode=lambda text: ghilli.encode(text).ids,
                custom_decode=ghilli.decode,
            )
        )

    if llama_path is not None:
        if not llama_path.exists():
            raise FileNotFoundError(f"Local Llama tokenizer not found: {llama_path}")
        tokenizer_json = llama_path / "tokenizer.json" if llama_path.is_dir() else llama_path
        if not tokenizer_json.is_file():
            raise FileNotFoundError(f"Local Llama tokenizer.json not found: {tokenizer_json}")
        llama = HFTokenizer.from_file(str(tokenizer_json))
        tokenizers.append(EncodingAdapter("llama-local", llama, None, llama))
    return tokenizers


def sentences(text: str) -> list[str]:
    return [part for part in SENTENCE_SPLIT.split(text) if part.strip()]


def measure(adapter: EncodingAdapter, docs: list[str]) -> dict[str, float]:
    started = time.perf_counter()
    encoded = [adapter.encode(doc) for doc in docs]
    elapsed = max(time.perf_counter() - started, 1e-9)
    total_tokens = sum(map(len, encoded))
    total_chars = sum(len(doc) for doc in docs)
    total_words = sum(len(doc.split()) for doc in docs)
    sentence_pairs = [
        (sentence, adapter.encode(sentence))
        for doc in docs
        for sentence in sentences(doc)
    ]
    sentence_tokens = sum(len(ids) for _, ids in sentence_pairs)
    sentence_count = len(sentence_pairs)
    text_bytes = sum(len(doc.encode("utf-8")) for doc in docs)
    result = {
        "tokens_per_word": total_tokens / max(total_words, 1),
        "tokens_per_sentence": sentence_tokens / max(sentence_count, 1),
        "tokens_per_character": total_tokens / max(total_chars, 1),
        "bytes_per_token": text_bytes / max(total_tokens, 1),
        "lossless_pct": 100.0
        * sum(adapter.decode(ids) == doc for doc, ids in zip(docs, encoded))
        / max(len(docs), 1),
        "encode_MB_per_sec": text_bytes / 1_000_000 / elapsed,
        "documents": float(len(docs)),
        "sentences": float(sentence_count),
    }
    if adapter.hf_tokenizer is None and adapter.metric_encoder is None:
        result.update(
            {
                "unk_pct": float("nan"),
                "docs_with_unk_pct": float("nan"),
                "cluster_break_pct": float("nan"),
                "pulli_split_pct": float("nan"),
                "inside_char_pct": float("nan"),
            }
        )
        return result

    if adapter.unk_token_id is not None:
        unk_token_id = adapter.unk_token_id
    elif isinstance(adapter.hf_tokenizer, HFTokenizer):
        unk_token_id = adapter.hf_tokenizer.token_to_id("<unk>")
    else:
        unk_token_id = getattr(adapter.hf_tokenizer, "unk_token_id", None)
    unk_counts: list[int] = []
    bounds = breaks = pulli = inside = 0
    for doc in docs:
        if isinstance(adapter.hf_tokenizer, HFTokenizer):
            encoding = adapter.hf_tokenizer.encode(doc, add_special_tokens=False)
            ids = encoding.ids
            offsets = encoding.offsets
            pieces = encoding.tokens
        elif adapter.metric_encoder is not None:
            encoding = adapter.metric_encoder(doc)
            ids = encoding.ids
            offsets = encoding.offsets
            pieces = encoding.tokens
        else:
            encoded = adapter.hf_tokenizer(
                doc,
                add_special_tokens=False,
                return_offsets_mapping=getattr(adapter.hf_tokenizer, "is_fast", False),
            )
            ids = encoded["input_ids"]
            offsets = encoded.get("offset_mapping", [])
            pieces = encoded.tokens() if getattr(adapter.hf_tokenizer, "is_fast", False) else []
        unk_counts.append(
            ids.count(unk_token_id) if unk_token_id is not None else 0
        )
        previous_end = 0
        for piece, (start, end) in zip(pieces, offsets):
            if start >= end or piece == "▁":
                continue
            if start > 0:
                bounds += 1
                if start < previous_end:
                    inside += 1
                else:
                    pulli += doc[start] == PULLI
                    breaks += bool(
                        MARK.match(doc[start]) and TAMIL.match(doc[start - 1])
                    )
            previous_end = max(previous_end, end)

    result.update(
        {
            "unk_pct": 100 * sum(unk_counts) / max(total_tokens, 1),
            "docs_with_unk_pct": 100
            * sum(count > 0 for count in unk_counts)
            / max(len(unk_counts), 1),
            "cluster_break_pct": 100 * breaks / max(bounds, 1),
            "pulli_split_pct": 100 * pulli / max(bounds, 1),
            "inside_char_pct": 100 * inside / max(bounds, 1),
        }
    )
    return result


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run(
    root: Path,
    output_dir: Path,
    input_path: Path | None,
    max_docs: int,
    ghilli_path: Path | None,
    llama_path: Path | None,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=False)
    adapters = load_tokenizers(root, ghilli_path, llama_path)
    if not adapters:
        raise RuntimeError("No baseline or local tokenizer could be loaded.")

    data_path = input_path or root / "data" / "test_fineweb.txt"
    datasets: dict[str, list[str]] = {}
    if data_path.is_file():
        docs = read_lines(data_path, max_docs)
        if docs:
            datasets[data_path.stem] = docs
    if not datasets:
        datasets["empty-input"] = []

    detail_rows: list[dict[str, Any]] = []
    overall_rows: list[dict[str, Any]] = []
    custom_path = root / "data" / "custom_strings.txt"
    custom_output = output_dir / "custom_strings.txt"
    custom_lines = read_lines(custom_path, 200) if custom_path.is_file() else []
    with custom_output.open("w", encoding="utf-8") as output:
        for text in custom_lines:
            output.write(f"\n{text}\n")
            for adapter in adapters:
                ids = adapter.encode(text)
                output.write(f"  {adapter.name}: {len(ids)} tokens; lossless={adapter.decode(ids) == text}\n")

    for dataset_name, docs in datasets.items():
        for adapter in adapters:
            row = measure(adapter, docs)
            detail_rows.append({"dataset": dataset_name, "tokenizer": adapter.name, **row})
            overall_rows.append({"tokenizer": adapter.name, "dataset": dataset_name, **row})

    metrics = [
        "tokens_per_word",
        "tokens_per_sentence",
        "tokens_per_character",
        "bytes_per_token",
        "lossless_pct",
        "encode_MB_per_sec",
        "unk_pct",
        "docs_with_unk_pct",
        "cluster_break_pct",
        "pulli_split_pct",
        "inside_char_pct",
        "documents",
        "sentences",
    ]
    write_csv(output_dir / "by_dataset.csv", ["dataset", "tokenizer", *metrics], detail_rows)
    write_csv(output_dir / "overall.csv", ["tokenizer", "dataset", *metrics], overall_rows)
    report = {
        "root": str(root.resolve()),
        "input": str(data_path.resolve()) if data_path.is_file() else "pending",
        "output_dir": str(output_dir.resolve()),
        "comparators": [adapter.name for adapter in adapters],
        "dataset_document_counts": {name: len(docs) for name, docs in datasets.items()},
        "training_overlap_check": (
            "not performed; the training corpus is not included in this project"
        ),
        "ghilli": "included" if ghilli_path else "pending (no Ghilli file supplied)",
        "llama": "included" if llama_path else "pending (no local Llama tokenizer supplied)",
        "results": detail_rows,
    }
    (output_dir / "run.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (output_dir / "REPORT.md").write_text(
        "# Benchmark run\n\n"
        f"- Input documents: {sum(len(docs) for docs in datasets.values())}\n"
        f"- Tokenizers: {', '.join(adapter.name for adapter in adapters)}\n"
        "- Unigram corpus basis: 200 MB target; every fifth line of the cleaned 1,000 MB BPE corpus.\n"
        "- Training overlap check: not performed; training corpus is not included.\n"
        f"- Ghilli comparison: {'included' if ghilli_path else 'not included in this run'}.\n"
        f"- Llama comparison: {'included' if llama_path else 'not included in this run'}.\n\n"
        "| dataset | tokenizer | " + " | ".join(metrics) + " |\n"
        + "|" + "---|" * (len(metrics) + 2) + "\n"
        + "".join(
            "| " + " | ".join(str(row.get(key, "")) for key in ["dataset", "tokenizer", *metrics]) + " |\n"
            for row in detail_rows
        ),
        encoding="utf-8",
    )
    print(f"Saved benchmark output to {output_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--max-docs", type=int, default=2_000)
    parser.add_argument("--ghilli-tokenizer", type=Path)
    parser.add_argument("--llama-tokenizer", type=Path)
    args = parser.parse_args()
    if args.max_docs < 1:
        parser.error("--max-docs must be positive.")
    root = args.root
    output_dir = args.output_dir or (
        root / "results" / datetime.now().strftime("run-%Y%m%d-%H%M%S")
    )
    run(root, output_dir, args.input, args.max_docs, args.ghilli_tokenizer, args.llama_tokenizer)


if __name__ == "__main__":
    main()
