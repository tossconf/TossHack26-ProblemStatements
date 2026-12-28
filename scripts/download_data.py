"""Download bounded source text files; this script is never run by tests."""

from __future__ import annotations

import argparse
import os
import urllib.request
from pathlib import Path
from typing import Iterable

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download, list_repo_files

SOURCES = {
    "sangraha": ("ai4bharat/sangraha", "verified/tam/", 700),
    "indiccorp": ("ai4bharat/IndicCorpV2", None, 200),
    "wikipedia": ("wikimedia/wikipedia", "20231101.ta/", 100),
}
FINEWEB = ("HuggingFaceFW/fineweb-2", "data/tam_Taml/test/")


def parquet_texts(repo: str, prefix: str, temp_dir: Path) -> Iterable[str]:
    files = sorted(
        name
        for name in list_repo_files(repo, repo_type="dataset")
        if name.startswith(prefix) and name.endswith(".parquet")
    )
    if not files:
        raise FileNotFoundError(f"No parquet files found for {repo}/{prefix}")
    for name in files:
        path = hf_hub_download(repo, name, repo_type="dataset", local_dir=temp_dir)
        parquet = pq.ParquetFile(path)
        column = "text" if "text" in parquet.schema.names else "content"
        if column not in parquet.schema.names:
            raise ValueError(f"No text/content column in {repo}/{name}")
        for batch in parquet.iter_batches(batch_size=64, columns=[column]):
            yield from batch.column(0).to_pylist()


def indiccorp_texts() -> Iterable[str]:
    url = "https://huggingface.co/datasets/ai4bharat/IndicCorpV2/resolve/main/data/ta.txt"
    with urllib.request.urlopen(url, timeout=60) as response:
        for line in response:
            yield line.decode("utf-8", errors="replace")


def save_limited(label: str, target_mb: int, texts: Iterable[str], out_dir: Path) -> int:
    target_bytes = target_mb * 1_000_000
    written = 0
    out_path = out_dir / f"{label}.txt"
    with out_path.open("w", encoding="utf-8", newline="\n") as output:
        for text in texts:
            if not text:
                continue
            encoded = (str(text).strip() + "\n").encode("utf-8")
            if not encoded.strip():
                continue
            output.write(encoded.decode("utf-8"))
            written += len(encoded)
            if written >= target_bytes:
                break
    if written == 0:
        raise RuntimeError(f"No text was downloaded for {label}")
    print(f"{label}: {written / 1_000_000:.3f} MB -> {out_path}")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--sangraha-mb", type=int, default=700)
    parser.add_argument("--indiccorp-mb", type=int, default=200)
    parser.add_argument("--wikipedia-mb", type=int, default=100)
    parser.add_argument("--fineweb-mb", type=int, default=5)
    args = parser.parse_args()
    if min(args.sangraha_mb, args.indiccorp_mb, args.wikipedia_mb, args.fineweb_mb) <= 0:
        parser.error("All target sizes must be positive.")
    raw_dir = args.data_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = args.data_dir / "tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    sizes = {
        "sangraha": args.sangraha_mb,
        "indiccorp": args.indiccorp_mb,
        "wikipedia": args.wikipedia_mb,
    }
    for name, (repo, prefix, _) in SOURCES.items():
        if name == "indiccorp":
            texts = indiccorp_texts()
        else:
            assert prefix is not None
            texts = parquet_texts(repo, prefix, temp_dir)
        save_limited(name, sizes[name], texts, raw_dir)

    test_texts = parquet_texts(FINEWEB[0], FINEWEB[1], temp_dir)
    save_limited("test_fineweb", args.fineweb_mb, test_texts, args.data_dir)


if __name__ == "__main__":
    main()
