"""Clean, deduplicate, exclude test lines, and derive the 200 MB Unigram sample."""

from __future__ import annotations

import argparse
import hashlib
import unicodedata
from pathlib import Path

SOURCE_LIMITS_MB = {"sangraha": 700, "indiccorp": 200, "wikipedia": 100}
SAMPLE_EVERY = 5


def normalize_line(line: str) -> str:
    return unicodedata.normalize("NFC", " ".join(line.split()))


def line_hash(line: str) -> bytes:
    normalized = normalize_line(line)
    return hashlib.blake2b(normalized.encode("utf-8"), digest_size=8).digest()


def load_test_hashes(test_path: Path) -> set[bytes]:
    hashes: set[bytes] = set()
    if test_path.exists():
        with test_path.open(encoding="utf-8") as test_file:
            for line in test_file:
                normalized = normalize_line(line)
                if normalized:
                    hashes.add(hashlib.blake2b(normalized.encode("utf-8"), digest_size=8).digest())
    return hashes


def build_corpus(data_dir: Path, output_dir: Path, min_chars: int = 20) -> tuple[Path, Path, dict[str, int]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    test_path = data_dir / "fineweb_test.txt"
    if not test_path.exists():
        test_path = data_dir / "test_fineweb.txt"
    test_hashes = load_test_hashes(test_path)
    seen: set[bytes] = set()
    corpus_path = output_dir / "train_clean_1gb.txt"
    stats: dict[str, int] = {}
    with corpus_path.open("w", encoding="utf-8", newline="\n") as corpus:
        for source, target_mb in SOURCE_LIMITS_MB.items():
            path = data_dir / "raw" / f"{source}.txt"
            if not path.is_file():
                raise FileNotFoundError(f"Required source file is missing: {path}")
            target_bytes = target_mb * 1_000_000
            written = 0
            with path.open(encoding="utf-8") as source_file:
                for raw_line in source_file:
                    line = normalize_line(raw_line)
                    if len(line) < min_chars:
                        continue
                    digest = hashlib.blake2b(line.encode("utf-8"), digest_size=8).digest()
                    if digest in test_hashes or digest in seen:
                        continue
                    seen.add(digest)
                    encoded = (line + "\n").encode("utf-8")
                    corpus.write(encoded.decode("utf-8"))
                    written += len(encoded)
                    if written >= target_bytes:
                        break
            stats[source] = written
            print(f"{source}: {written / 1_000_000:.3f} MB")

    sample_path = output_dir / "train_sample_200mb.txt"
    with corpus_path.open("rb") as source, sample_path.open("wb") as sample:
        for line_number, line in enumerate(source):
            if line_number % SAMPLE_EVERY == 0:
                sample.write(line)
    print(
        f"BPE corpus: {corpus_path.stat().st_size / 1_000_000:.3f} MB; "
        f"every-fifth-line Unigram sample: {sample_path.stat().st_size / 1_000_000:.3f} MB"
    )
    return corpus_path, sample_path, stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--min-chars", type=int, default=20)
    args = parser.parse_args()
    if args.min_chars < 1:
        parser.error("--min-chars must be positive.")
    build_corpus(args.data_dir, args.output_dir, args.min_chars)


if __name__ == "__main__":
    main()
