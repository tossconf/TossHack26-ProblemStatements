"""Train a new Unigram tokenizer from the every-fifth-line, 200 MB sample."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers


def train(
    corpus: Path,
    output_dir: Path,
    vocab_size: int,
    shrinking_factor: float,
    n_sub_iterations: int,
    max_piece_length: int,
) -> None:
    if not corpus.is_file():
        raise FileNotFoundError(corpus)
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing output directory: {output_dir}")
    output_dir.mkdir(parents=True)
    special_tokens = ["<pad>", "<s>", "</s>", "<unk>"]
    tokenizer = Tokenizer(models.Unigram())
    tokenizer.pre_tokenizer = pre_tokenizers.Metaspace(replacement="▁", prepend_scheme="always")
    tokenizer.decoder = decoders.Metaspace(replacement="▁", prepend_scheme="always")
    trainer = trainers.UnigramTrainer(
        vocab_size=vocab_size,
        special_tokens=special_tokens,
        unk_token="<unk>",
        shrinking_factor=shrinking_factor,
        n_sub_iterations=n_sub_iterations,
        max_piece_length=max_piece_length,
        show_progress=True,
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
        "algorithm": "unigram",
        "vocab_size_requested": vocab_size,
        "shrinking_factor": shrinking_factor,
        "n_sub_iterations": n_sub_iterations,
        "max_piece_length": max_piece_length,
        "corpus_path": str(corpus),
        "corpus_size_bytes": corpus.stat().st_size,
        "corpus_size_mb": round(corpus.stat().st_size / 1_000_000, 3),
        "corpus_lineage": "200 MB target; every fifth line of cleaned 1,000 MB BPE corpus",
        "trained_for_this_run": True,
    }
    (output_dir / "training_meta.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("data/processed/train_sample_200mb.txt"))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--vocab-size", type=int, default=32_000)
    parser.add_argument("--shrinking-factor", type=float, default=0.75)
    parser.add_argument("--n-sub-iterations", type=int, default=2)
    parser.add_argument("--max-piece-length", type=int, default=16)
    args = parser.parse_args()
    if args.vocab_size < 4 or args.n_sub_iterations < 1 or args.max_piece_length < 1:
        parser.error("Invalid Unigram training setting.")
    if not 0 < args.shrinking_factor < 1:
        parser.error("--shrinking-factor must be between 0 and 1.")
    train(
        args.corpus,
        args.output_dir,
        args.vocab_size,
        args.shrinking_factor,
        args.n_sub_iterations,
        args.max_piece_length,
    )


if __name__ == "__main__":
    main()
