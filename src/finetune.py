import json
from pathlib import Path
from typing import Dict, List

from datasets import Dataset
from sentence_transformers import (
    SentenceTransformer,
    SentenceTransformerTrainer,
    SentenceTransformerTrainingArguments,
    losses,
)

from src.evaluator import compute_metrics, load_eval_queries
from src.retriever import TamilRetriever, load_records

BASE_MODEL = "intfloat/multilingual-e5-small"
TRIPLES_PATH = Path("data/triples/train_triples.jsonl")
CORPUS_PATH = Path("data/processed/aathichoodi.jsonl")
EVAL_PATH = Path("data/eval/manual_queries.jsonl")
OUTPUT_DIR = Path("models/e5-small-tamil-lit")


def load_triples_as_dataset(path: Path) -> Dataset:
    anchors: List[str] = []
    positives: List[str] = []
    negatives: List[str] = []

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            # Keep E5's required "query: " and "passage: " prefixes
            anchors.append(f"query: {row['query']}")
            positives.append(f"passage: {row['positive']}")
            negatives.append(f"passage: {row['hard_negative']}")

    return Dataset.from_dict(
        {
            "anchor": anchors,
            "positive": positives,
            "negative": negatives,
        }
    )


def evaluate_model(model_path_or_name: str, records: List[Dict], queries: List[Dict]) -> Dict:
    retriever = TamilRetriever(records, model_name=model_path_or_name, enable_vector=True)
    return {
        "vector": compute_metrics(retriever, queries, mode="vector", top_k=5),
        "hybrid": compute_metrics(retriever, queries, mode="hybrid", top_k=5),
    }


def main() -> None:
    if not TRIPLES_PATH.exists():
        raise FileNotFoundError(f"Missing {TRIPLES_PATH}. Run `python -m src.triples` first.")

    records = load_records(CORPUS_PATH)
    queries = load_eval_queries(EVAL_PATH)

    print("1. Evaluating BASE model before fine-tuning...")
    before = evaluate_model(BASE_MODEL, records, queries)
    print(f"   Before -> Vector MRR: {before['vector']['mrr']} | Hybrid MRR: {before['hybrid']['mrr']}")

    print("2. Loading triples dataset and fine-tuning...")
    train_dataset = load_triples_as_dataset(TRIPLES_PATH)
    model = SentenceTransformer(BASE_MODEL)
    loss = losses.MultipleNegativesRankingLoss(model)

    args = SentenceTransformerTrainingArguments(
        output_dir=str(OUTPUT_DIR),
        num_train_epochs=3,
        per_device_train_batch_size=4,
        learning_rate=2e-5,
        warmup_ratio=0.1,
        logging_steps=1,
        save_strategy="no",
    )

    trainer = SentenceTransformerTrainer(
        model=model,
        args=args,
        train_dataset=train_dataset,
        loss=loss,
    )
    trainer.train()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save(str(OUTPUT_DIR))
    print(f"   Saved fine-tuned model -> {OUTPUT_DIR}")

    print("3. Evaluating FINE-TUNED model...")
    after = evaluate_model(str(OUTPUT_DIR), records, queries)
    print(f"   After  -> Vector MRR: {after['vector']['mrr']} | Hybrid MRR: {after['hybrid']['mrr']}")


if __name__ == "__main__":
    main()