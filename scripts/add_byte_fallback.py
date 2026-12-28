"""Add UTF-8 byte fallback to copied Unigram models without retraining them."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from tokenizers import Tokenizer, decoders


def write_metadata(source: Path, destination: Path, converted: bool) -> None:
    source_meta = source / "training_meta.json"
    metadata = json.loads(source_meta.read_text(encoding="utf-8")) if source_meta.exists() else {
        "algorithm": "unigram",
        "vocab_size": "pending",
        "corpus_path": "pending",
        "corpus_size_mb": "200 MB target; every fifth line of cleaned 1,000 MB BPE corpus",
        "training_settings": "pending; source metadata absent",
    }
    metadata.update(
        {
            "byte_fallback": True,
            "derived_from": source.name,
            "conversion": "add byte tokens and ByteFallback decoder; no retraining",
            "conversion_applied_by_script": converted,
        }
    )
    (destination / "training_meta.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def add_fallback(source: Path) -> Path:
    source_json = source / "tokenizer.json"
    if not source_json.is_file():
        raise FileNotFoundError(source_json)
    destination = source.with_name(source.name + "-bytes")
    if destination.exists():
        if not (destination / "tokenizer.json").is_file():
            raise FileExistsError(f"Destination exists but has no tokenizer: {destination}")
        write_metadata(source, destination, converted=False)
        return destination

    spec = json.loads(source_json.read_text(encoding="utf-8"))
    model = spec.get("model", {})
    if model.get("type") != "Unigram":
        raise ValueError(f"Expected a Unigram model: {source_json}")
    vocabulary = model.get("vocab", [])
    if not vocabulary:
        raise ValueError(f"Unigram vocabulary is empty: {source_json}")
    lowest_score = min(score for _, score in vocabulary)
    existing = {piece for piece, _ in vocabulary}
    vocabulary.extend(
        [f"<0x{value:02X}>", lowest_score]
        for value in range(256)
        if f"<0x{value:02X}>" not in existing
    )
    model["byte_fallback"] = True
    tokenizer = Tokenizer.from_str(json.dumps(spec, ensure_ascii=False))
    tokenizer.decoder = decoders.Sequence(
        [
            decoders.ByteFallback(),
            decoders.Metaspace(replacement="▁", prepend_scheme="always"),
        ]
    )
    destination.mkdir(parents=True)
    tokenizer.save(str(destination / "tokenizer.json"))
    for config_name in ("tokenizer_config.json", "special_tokens_map.json"):
        config_path = source / config_name
        if config_path.is_file():
            shutil.copy2(config_path, destination / config_name)
    write_metadata(source, destination, converted=True)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("tokenizers"))
    args = parser.parse_args()
    sources = sorted(
        path
        for path in args.root.glob("tamil-unigram-*")
        if path.is_dir() and not path.name.endswith("-bytes")
    )
    if not sources:
        raise FileNotFoundError(f"No Unigram tokenizer folders under {args.root}")
    for source in sources:
        output = add_fallback(source)
        check = Tokenizer.from_file(str(output / "tokenizer.json"))
        has_fallback = '"byte_fallback":true' in check.to_str().replace(" ", "")
        print(f"{output}: byte_fallback={has_fallback}")


if __name__ == "__main__":
    main()
