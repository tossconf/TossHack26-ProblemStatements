from pathlib import Path

from scripts.build_corpus import build_corpus, line_hash, load_test_hashes, normalize_line


def test_normalization_collapses_whitespace_and_uses_nfc():
    assert normalize_line("தமிழ்\t  மொழி\n") == "தமிழ் மொழி"
    assert line_hash("same   words") == line_hash("same words")


def test_test_hashes_use_same_whitespace_normalization(tmp_path: Path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("test   line\n", encoding="utf-8")
    hashes = load_test_hashes(test_file)
    assert line_hash("test line") in hashes


def test_builder_excludes_test_lines_and_deduplicates_without_clearing(tmp_path: Path):
    data = tmp_path / "data"
    raw = data / "raw"
    raw.mkdir(parents=True)
    (data / "fineweb_test.txt").write_text("held   out text\n", encoding="utf-8")
    (raw / "sangraha.txt").write_text(
        "held out text\nunique first line\nunique first   line\n", encoding="utf-8"
    )
    (raw / "indiccorp.txt").write_text("another unique line\n", encoding="utf-8")
    (raw / "wikipedia.txt").write_text("third unique line\n", encoding="utf-8")

    corpus, sample, stats = build_corpus(data, tmp_path / "processed", min_chars=1)

    lines = corpus.read_text(encoding="utf-8").splitlines()
    assert lines == ["unique first line", "another unique line", "third unique line"]
    assert sample.read_text(encoding="utf-8").splitlines() == [lines[0]]
    assert stats["sangraha"] > 0


def test_unigram_sample_keeps_every_fifth_line(tmp_path: Path):
    data = tmp_path / "data"
    raw = data / "raw"
    raw.mkdir(parents=True)
    (data / "fineweb_test.txt").write_text("", encoding="utf-8")
    for source in ("sangraha", "indiccorp", "wikipedia"):
        (raw / f"{source}.txt").write_text(
            "\n".join(f"line number {i:02d}" for i in range(12)) + "\n", encoding="utf-8"
        )
    corpus, sample, _ = build_corpus(data, tmp_path / "processed", min_chars=1)
    original = corpus.read_text(encoding="utf-8").splitlines()
    selected = sample.read_text(encoding="utf-8").splitlines()
    assert selected == original[::5]
