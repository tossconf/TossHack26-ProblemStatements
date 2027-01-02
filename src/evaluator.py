import json
from pathlib import Path
from typing import Dict, List


def load_eval_queries(path: Path) -> List[Dict]:
    queries = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                queries.append(json.loads(line))
    return queries


def compute_metrics(
    retriever,
    queries: List[Dict],
    mode: str = "hybrid",
    top_k: int = 5,
) -> Dict[str, float]:
    """Evaluate Recall@K and MRR for a given retrieval mode ('bm25', 'vector', 'hybrid')."""
    if not queries:
        return {"recall_at_k": 0.0, "mrr": 0.0, "total_queries": 0}

    hits = 0
    rr_sum = 0.0

    for item in queries:
        q = item["query"]
        expected_ids = set(item["expected_ids"])

        if mode == "bm25":
            results = retriever.search_bm25(q, top_k=top_k)
        elif mode == "vector":
            results = retriever.search_vector(q, top_k=top_k)
        elif mode == "hybrid":
            results = retriever.search_hybrid(q, top_k=top_k)
        else:
            raise ValueError(f"Unknown mode: {mode}")

        retrieved_ids = [r["id"] for r in results]

        # Recall@K: did at least one expected verse appear in top K?
        if any(doc_id in expected_ids for doc_id in retrieved_ids):
            hits += 1

        # MRR: 1 / rank of the FIRST expected verse found
        for rank, doc_id in enumerate(retrieved_ids, start=1):
            if doc_id in expected_ids:
                rr_sum += 1.0 / rank
                break

    total = len(queries)
    return {
        "mode": mode,
        "top_k": top_k,
        "total_queries": total,
        "recall_at_k": round(hits / total, 4),
        "mrr": round(rr_sum / total, 4),
    }