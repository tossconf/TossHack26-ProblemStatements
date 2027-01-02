# Tamil Literature RAG Pipeline

An end-to-end pipeline for turning classical Tamil literature (*Aathichoodi*, *Thirukkural*, *Naladiyar*) into AI-ready retrieval and fine-tuning datasets, complete with Hybrid RRF search, evaluation, fine-tuning, and a local FastAPI web UI.

## Key Features
- **Unicode NFC Normalization & Verse-Level Chunking** (`src/normalize.py`, `src/chunker.py`): Cleans text and preserves 1 verse = 1 structured JSONL record (no mid-verse splitting).
- **Hard-Negative Triple Generation** (`src/triples.py`): Mines `(query, positive, hard_negative)` triples for embedding fine-tuning.
- **Hybrid RRF Retrieval** (`src/retriever.py`): Combines BM25 keyword search (ignoring zero-score matches) with `intfloat/multilingual-e5-small` dense embeddings using Reciprocal Rank Fusion.
- **Quantitative Evaluation** (`src/evaluator.py`): Measures `Recall@K` and `MRR` against `data/eval/manual_queries.jsonl`.
- **Fine-Tuning Pipeline** (`src/finetune.py`): Fine-tunes `intfloat/multilingual-e5-small` with `MultipleNegativesRankingLoss` while preserving E5's `"query: "` and `"passage: "` prefixes.
- **Web App** (`src/api.py`, `web/index.html`): Interactive FastAPI backend (with in-memory model caching) and single-page UI for ingesting text, searching, and running benchmarks.

## Benchmark Results (Sample Eval Set: `manual_queries.jsonl`)

| Stage / Model | Mode | MRR | Notes |
|---|---|---|---|
| Base `intfloat/multilingual-e5-small` | Vector | `0.6667` | Offline local embeddings |
| Base `intfloat/multilingual-e5-small` | Hybrid RRF (BM25 + Vector) | `0.6667` | Zero-score BM25 matches ignored |
| Fine-tuned `e5-small-tamil-lit` (3 epochs) | Vector | **`1.0000`** | Loss: `1.842 → 1.706` (5.9s) |
| Fine-tuned `e5-small-tamil-lit` (3 epochs) | Hybrid RRF | **`1.0000`** | Evaluated on `manual_queries.jsonl` |

> *Note: The fine-tuning benchmark above was trained and evaluated on the same 4-query sample set (`data/eval/manual_queries.jsonl`) to verify the training loop end-to-end. A held-out train/test split is recommended for measuring real-world generalization.*

## Quickstart
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-ml.txt

# Run unit tests
python -m pytest -v

# Generate hard-negative triples & fine-tune
python -m src.triples
python -m src.finetune

# Start the web UI at [http://127.0.0.1:8000](http://127.0.0.1:8000)
uvicorn src.api:app --reload