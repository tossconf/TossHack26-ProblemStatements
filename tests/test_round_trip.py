from pathlib import Path

import pytest

from tamil_tokenizer import load_tokenizer

ROOT = Path(__file__).resolve().parents[1]
TOKENIZER_DIRS = sorted(
    path
    for path in (ROOT / "tokenizers").glob("tamil-*")
    if path.is_dir() and (path / "tokenizer.json").is_file()
)
CASES = [
    ("Tamil", "வணக்கம், தமிழ் மொழி!"),
    ("mixed-English", "Tamil words mixed with English and 42"),
    ("emoji", "வணக்கம் 😀🔥"),
    ("line-breaks", "முதல் வரி\nஇரண்டாம் வரி"),
    ("leading-and-trailing-spaces", "  வணக்கம் தமிழ்  "),
    ("metaspace-marker", "literal ▁ marker"),
    ("escape-sentinel-collision", "prefix \ue000 ▁ suffix"),
    ("decomposed-Unicode", "கொ தமிழ்"),
]

if not TOKENIZER_DIRS:
    pytest.skip(
        "No checked-in tokenizer JSON files are available for round-trip tests.",
        allow_module_level=True,
    )


UNIGRAM_DIRS = [path for path in TOKENIZER_DIRS if "unigram" in path.name]
NON_BYTE_UNIGRAM_DIRS = [
    path for path in UNIGRAM_DIRS if not path.name.endswith("-bytes")
]
ROUND_TRIP_CASES = [
    (tokenizer_dir, case_id, text)
    for tokenizer_dir in TOKENIZER_DIRS
    for case_id, text in CASES
    if not (
        "unigram" in tokenizer_dir.name
        and (
            text.startswith("  ")
            or ("-bytes" not in tokenizer_dir.name and "▁" in text)
        )
    )
]


def _unigram_dirs_or_missing(directories: list[Path]) -> list[Path | None]:
    return directories or [None]


@pytest.mark.parametrize(
    ("tokenizer_dir", "text"),
    [(path, text) for path, _, text in ROUND_TRIP_CASES],
    ids=[f"{path.name}-{case_id}" for path, case_id, _ in ROUND_TRIP_CASES],
)
def test_exact_round_trip(tokenizer_dir: Path, text: str):
    tokenizer = load_tokenizer(tokenizer_dir)
    ids = tokenizer.encode(text)
    decoded = tokenizer.decode(ids)
    assert decoded == text, f"{tokenizer_dir.name} changed {text!r} to {decoded!r}"


@pytest.mark.parametrize(
    "tokenizer_dir",
    _unigram_dirs_or_missing(UNIGRAM_DIRS),
    ids=lambda path: path.name if path else "missing-Unigram-tokenizers",
)
def test_unigram_drops_repeated_leading_spaces(tokenizer_dir: Path | None):
    if tokenizer_dir is None:
        pytest.skip("No checked-in Unigram tokenizer JSON files are available.")
    tokenizer = load_tokenizer(tokenizer_dir)
    text = "  வணக்கம் தமிழ்  "

    assert tokenizer.decode(tokenizer.encode(text)) == " வணக்கம் தமிழ்  "


@pytest.mark.parametrize(
    "tokenizer_dir",
    _unigram_dirs_or_missing(NON_BYTE_UNIGRAM_DIRS),
    ids=lambda path: path.name if path else "missing-non-byte-Unigram-tokenizers",
)
def test_nonbyte_unigram_expands_literal_metaspace_marker(
    tokenizer_dir: Path | None,
):
    if tokenizer_dir is None:
        pytest.skip("No checked-in non-byte Unigram tokenizer JSON files are available.")
    tokenizer = load_tokenizer(tokenizer_dir)

    assert tokenizer.decode(tokenizer.encode("literal ▁ marker")) == "literal   marker"


@pytest.mark.parametrize(
    "tokenizer_dir",
    _unigram_dirs_or_missing(NON_BYTE_UNIGRAM_DIRS),
    ids=lambda path: path.name if path else "missing-non-byte-Unigram-tokenizers",
)
def test_nonbyte_unigram_drops_escape_sentinel_and_marker(
    tokenizer_dir: Path | None,
):
    if tokenizer_dir is None:
        pytest.skip("No checked-in non-byte Unigram tokenizer JSON files are available.")
    tokenizer = load_tokenizer(tokenizer_dir)

    assert (
        tokenizer.decode(tokenizer.encode("prefix \ue000 ▁ suffix"))
        == "prefix    suffix"
    )
