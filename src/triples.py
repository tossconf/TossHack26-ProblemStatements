import json
from pathlib import Path
from typing import Dict, List

from src.evaluator import load_eval_queries
from src.retriever import TamilRetriever, load_records


def build_triples(
    records: List[Dict],
    queries: List[Dict],
    retriever: TamilRetriever,
    top_k_candidates: int = 5,
) -> List[Dict]:
    """Generate (query, positive, hard_negative) triples using BM25/Hybrid hard negatives."""
    id_to_record = {r["id"]: r for r in records}
    triples: List[Dict] = []

    for item in queries:
        q = item["query"]
        expected_ids = set(item["expected_ids"])

        # Pick the first valid positive verse
        pos_id = next((eid for eid in expected_ids if eid in id_to_record), None)
        if not pos_id:
            continue
        pos_text = id_to_record[pos_id]["text"]

        # Retrieve top candidates and pick the highest-ranked WRONG verse as hard negative
        candidates = retriever.search_hybrid(q, top_k=top_k_candidates)
        hard_neg_text = None
        hard_neg_id = None

        for cand in candidates:
            if cand["id"] not in expected_ids:
                hard_neg_id = cand["id"]
                hard_neg_text = cand["text"]
                break

        # Fallback: pick any other verse in the corpus if all top_k were positives
        if hard_neg_text is None:
            for r in records:
                if r["id"] not in expected_ids:
                    hard_neg_id = r["id"]
                    hard_neg_text = r["text"]
                    break

        if hard_neg_text:
            triples.append({
                "query": q,
                "positive_id": pos_id,
                "positive": pos_text,
                "negative_id": hard_neg_id,
                "hard_negative": hard_neg_text,
            })

    return triples


def save_triples(triples: List[Dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for t in triples:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    records = load_records(Path("data/processed/aathichoodi.jsonl"))
    queries = load_eval_queries(Path("data/eval/manual_queries.jsonl"))
    retriever = TamilRetriever(records, enable_vector=True)

    triples = build_triples(records, queries, retriever)
    out = Path("data/triples/train_triples.jsonl")
    save_triples(triples, out)
    print(f"Saved {len(triples)} triples -> {out}")