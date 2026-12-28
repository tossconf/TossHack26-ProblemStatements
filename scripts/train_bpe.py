"""Train a new BPE tokenizer from an explicit cleaned corpus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers, processors, trainers


def train(corpus: Path, output_dir: Path, vocab_size: int, min_frequency: int) -> None:
    if not corpus.is_file():
        raise FileNotFoundError(corpus)
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing output directory: {output_dir}")
    output_dir.mkdir(parents=True)
    special_tokens = ["<pad>", "<s>", "</s>", "<unk>"]
    tokenizer = Tokenizer(models.BPE(unk_token="<unk>"))
    tokenizer.pre_tokenizer = pre_tokenizers.Sequence(
        [
            pre_tokenizers.Split(Regex(r" ?\S+|\s+"), behavior="isolated"),
            pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False),
        ]
    )
    tokenizer.decoder = decoders.ByteLevel()
    tokenizer.post_processor = processors.ByteLevel(trim_offsets=False)
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        min_frequency=min_frequency,
        special_tokens=special_tokens,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
    )
    tokenizer.train([str(corpus)], trainer)
    tokenizer.save(str(output_dir / "tokenizer.json"))
    (output_dir / "tokenizer_config.json").write_text(
        json.dumps(
            {
                "backend": "tokenizers",
                "bos_token": "<s>",
                "eos_token": "</s>",
                "pad_token": "<pad>",
                "tokenizer_class": "TokenizersBackend",
                "unk_token": "<unk>",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    metadata = {
        "algorithm": "BPE",
        "vocab_size_requested": vocab_size,
        "min_frequency": min_frequency,
        "corpus_path": str(corpus),
        "corpus_size_bytes": corpus.stat().st_size,
        "corpus_size_mb": round(corpus.stat().st_size / 1_000_000, 3),
        "trained_for_this_run": True,
    }
    (output_dir / "training_meta.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--vocab-size", type=int, default=32_000)
    parser.add_argument("--min-frequency", type=int, default=10)
    args = parser.parse_args()
    if args.vocab_size < 4 or args.min_frequency < 1:
        parser.error("Vocabulary size must be >=4 and minimum frequency must be positive.")
    train(args.corpus, args.output_dir, args.vocab_size, args.min_frequency)


if __name__ == "__main__":
    main()
