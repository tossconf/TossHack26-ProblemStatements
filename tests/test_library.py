from pathlib import Path

import pytest
from tokenizers import Tokenizer

from tamil_tokenizer import load_tokenizer


def require_tokenizer(path: Path) -> Path:
    if not (path / "tokenizer.json").is_file():
        pytest.skip(f"Required checked-in tokenizer is unavailable: {path.name}")
    return path


def test_load_encode_count_decode():
    root = Path(__file__).resolve().parents[1]
    tokenizer_path = require_tokenizer(root / "tokenizers" / "tamil-bpe-32k")
    tokenizer = load_tokenizer(tokenizer_path)
    text = "வணக்கம், தமிழ்!"
    ids = tokenizer.encode(text)
    assert tokenizer.count_tokens(text) == len(ids)
    assert tokenizer.decode(ids) == text


def test_missing_path_is_explicit(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_tokenizer(tmp_path / "missing")


def test_non_string_input_is_rejected():
    root = Path(__file__).resolve().parents[1]
    tokenizer = load_tokenizer(
        require_tokenizer(root / "tokenizers" / "tamil-bpe-32k")
    )
    with pytest.raises(TypeError):
        tokenizer.encode(42)  # type: ignore[arg-type]


def test_byte_unigram_escapes_literal_metaspace_marker():
    root = Path(__file__).resolve().parents[1]
    tokenizer_path = require_tokenizer(
        root / "tokenizers" / "tamil-unigram-64k-bytes"
    )
    tokenizer = load_tokenizer(tokenizer_path)
    original = Tokenizer.from_file(str(tokenizer_path / "tokenizer.json"))

    for text in ("literal ▁ marker", "▁", "▁prefix", "prefix▁", "\ue000▁"):
        ids = tokenizer.encode(text)

        assert tokenizer.decode(ids) == text
        assert tokenizer.count_tokens(text) == len(ids)
        if text == "literal ▁ marker":
            assert len(ids) == len(original.encode(text).ids) + 3
