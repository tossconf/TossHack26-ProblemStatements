from pathlib import Path

import pytest
import scripts.benchmark as benchmark
from scripts.benchmark import MARK, TAMIL, EncodingAdapter, load_tokenizers, measure, run
from tokenizers import Tokenizer, models, pre_tokenizers, processors


class LocalEncoding:
    def encode_ordinary(self, text: str) -> list[int]:
        return [ord(char) for char in text]

    def decode(self, token_ids: list[int]) -> str:
        return "".join(chr(token_id) for token_id in token_ids)


@pytest.fixture(autouse=True)
def prevent_tiktoken_network_access(monkeypatch):
    monkeypatch.setattr(
        benchmark.tiktoken,
        "get_encoding",
        lambda name: LocalEncoding(),
    )


def require_tokenizer(path: Path) -> Path:
    if not (path / "tokenizer.json").is_file():
        pytest.skip(f"Required checked-in tokenizer is unavailable: {path.name}")
    return path


def test_benchmark_runs_with_no_local_tokenizers(tmp_path: Path):
    root = tmp_path / "empty-project"
    root.mkdir()
    data = root / "data"
    data.mkdir()
    (data / "test_fineweb.txt").write_text("தமிழ் test sentence.\n", encoding="utf-8")
    output = root / "results" / "test-run"

    run(root, output, None, 100, None, None)

    report = (output / "REPORT.md").read_text(encoding="utf-8")
    csv = (output / "overall.csv").read_text(encoding="utf-8")
    assert "cl100k_base" in report
    assert "o200k_base" in report
    assert "Llama comparison: not included in this run" in report
    assert "tokens_per_sentence" in csv
    assert "tokens_per_character" in csv
    for metric in ("unk_pct", "cluster_break_pct", "pulli_split_pct"):
        assert metric in csv


def test_benchmark_refuses_to_overwrite_results(tmp_path: Path):
    root = tmp_path / "empty-project"
    root.mkdir()
    output = root / "existing"
    output.mkdir()

    try:
        run(root, output, None, 100, None, None)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Existing benchmark output directory was overwritten.")


def test_hugging_face_metrics_include_unknowns_and_cluster_breaks():
    root = Path(__file__).resolve().parents[1]
    hf_tokenizer = Tokenizer.from_file(
        str(
            require_tokenizer(root / "tokenizers" / "tamil-unigram-64k-bytes")
            / "tokenizer.json"
        )
    )
    adapter = EncodingAdapter("unigram", hf_tokenizer, None, hf_tokenizer)

    metrics = measure(adapter, ["கொ தமிழ்"])

    assert 0 <= metrics["unk_pct"] <= 100
    assert 0 <= metrics["cluster_break_pct"] <= 100
    assert 0 <= metrics["pulli_split_pct"] <= 100


def test_hugging_face_benchmark_excludes_added_special_tokens():
    hf_tokenizer = Tokenizer(
        models.WordLevel(
            {"[UNK]": 0, "hello": 1, "[CLS]": 2, "[SEP]": 3},
            unk_token="[UNK]",
        )
    )
    hf_tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    hf_tokenizer.post_processor = processors.TemplateProcessing(
        single="[CLS] $A [SEP]",
        pair="[CLS] $A [SEP] $B:1 [SEP]:1",
        special_tokens=[("[CLS]", 2), ("[SEP]", 3)],
    )
    adapter = EncodingAdapter("test", hf_tokenizer, None, hf_tokenizer)

    metrics = measure(adapter, ["hello"])

    assert adapter.encode("hello") == [1]
    assert metrics["tokens_per_word"] == 1
    assert metrics["lossless_pct"] == 100


def test_llama_tokenizer_loads_local_json_without_transformers(tmp_path: Path):
    root = tmp_path / "empty-project"
    (root / "tokenizers").mkdir(parents=True)
    llama_path = tmp_path / "llama"
    llama_path.mkdir()
    hf_tokenizer = Tokenizer(
        models.WordLevel(
            {"[UNK]": 0, "hello": 1, "[CLS]": 2, "[SEP]": 3},
            unk_token="[UNK]",
        )
    )
    hf_tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    hf_tokenizer.post_processor = processors.TemplateProcessing(
        single="[CLS] $A [SEP]",
        pair="[CLS] $A [SEP] $B:1 [SEP]:1",
        special_tokens=[("[CLS]", 2), ("[SEP]", 3)],
    )
    hf_tokenizer.save(str(llama_path / "tokenizer.json"))

    adapters = load_tokenizers(root, None, llama_path)
    llama = next(adapter for adapter in adapters if adapter.name == "llama-local")

    assert llama.encode("hello") == [1]
    assert llama.decode(llama.encode("hello")) == "hello"


def test_cluster_break_percentage_uses_legacy_all_boundary_denominator():
    root = Path(__file__).resolve().parents[1]
    hf_tokenizer = Tokenizer.from_file(
        str(
            require_tokenizer(root / "tokenizers" / "tamil-unigram-64k-bytes")
            / "tokenizer.json"
        )
    )
    adapter = EncodingAdapter("unigram", hf_tokenizer, None, hf_tokenizer)
    docs = ["கொ தமிழ்"]
    bounds = breaks = 0
    for doc in docs:
        encoding = hf_tokenizer.encode(doc)
        previous_end = 0
        for piece, (start, end) in zip(encoding.tokens, encoding.offsets):
            if start >= end or piece == "▁":
                continue
            if start > 0:
                bounds += 1
                if start >= previous_end and start < len(doc):
                    breaks += bool(
                        MARK.match(doc[start]) and TAMIL.match(doc[start - 1])
                    )
            previous_end = max(previous_end, end)

    metrics = measure(adapter, docs)

    assert metrics["cluster_break_pct"] == 100 * breaks / max(bounds, 1)
