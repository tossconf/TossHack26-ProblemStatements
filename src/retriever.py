import json
from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
from rank_bm25 import BM25Okapi

from src.normalize import normalize_tamil_text


def load_records(jsonl_path: Path) -> List[Dict]:
    records = []
    with jsonl_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def tokenize(text: str) -> List[str]:
    """Simple Unicode-normalized whitespace tokenizer for BM25."""
    return normalize_tamil_text(text).lower().split()


class TamilRetriever:
    def __init__(
        self,
        records: List[Dict],
        model_name: str = "intfloat/multilingual-e5-small",
        enable_vector: bool = True,
        model=None,
    ):
        self.records = records
        self.id_to_idx = {r["id"]: i for i, r in enumerate(records)}

        # 1. Build BM25 keyword index (always fast & offline)
        corpus_tokens = [tokenize(self._doc_text(r)) for r in records]
        self.bm25 = BM25Okapi(corpus_tokens)

        # 2. Reuse loaded model if passed, otherwise load once
        self.model = model
        self.embeddings = None
        if enable_vector:
            if self.model is None:
                from sentence_transformers import SentenceTransformer

                self.model = SentenceTransformer(model_name)
            passages = [f"passage: {self._doc_text(r)}" for r in records]
            self.embeddings = self.model.encode(
                passages,
                normalize_embeddings=True,
                show_progress_bar=False,
            )

    @staticmethod
    def _doc_text(record: Dict) -> str:
        text = record["text"]
        if record.get("commentary"):
            text = f"{text}\n{record['commentary']}"
        return text

    def search_bm25(self, query: str, top_k: int = 5) -> List[Dict]:
        q_tokens = tokenize(query)
        scores = self.bm25.get_scores(q_tokens)
        # Ignore zero-score matches so unrelated verses don't pollute RRF
        ranked = [
            (idx, float(score))
            for idx, score in enumerate(scores)
            if score > 0
        ]
        ranked.sort(key=lambda x: x[1], reverse=True)
        return [
            {**self.records[idx], "score": round(score, 4)}
            for idx, score in ranked[:top_k]
        ]

    def search_vector(self, query: str, top_k: int = 5) -> List[Dict]:
        if self.model is None or self.embeddings is None:
            raise RuntimeError("Vector search disabled or sentence-transformers not loaded.")
        q_norm = normalize_tamil_text(query)
        q_vec = self.model.encode(
            [f"query: {q_norm}"],
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        scores = np.dot(self.embeddings, q_vec)
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [
            {**self.records[int(idx)], "score": round(float(scores[int(idx)]), 4)}
            for idx in top_indices
        ]

    def search_hybrid(
        self,
        query: str,
        top_k: int = 5,
        k_rrf: int = 60,
        bm25_weight: float = 0.5,
        vector_weight: float = 1.0,
    ) -> List[Dict]:
        """Hybrid Reciprocal Rank Fusion (BM25 + Vector)."""
        if self.model is None:
            return self.search_bm25(query, top_k=top_k)

        pool_k = max(top_k * 3, 20)
        bm25_hits = self.search_bm25(query, top_k=pool_k)
        vec_hits = self.search_vector(query, top_k=pool_k)

        fused_scores: Dict[str, float] = {}
        for rank, hit in enumerate(bm25_hits, start=1):
            doc_id = hit["id"]
            fused_scores[doc_id] = fused_scores.get(doc_id, 0.0) + bm25_weight / (k_rrf + rank)

        for rank, hit in enumerate(vec_hits, start=1):
            doc_id = hit["id"]
            fused_scores[doc_id] = fused_scores.get(doc_id, 0.0) + vector_weight / (k_rrf + rank)

        ranked_ids = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            {**self.records[self.id_to_idx[doc_id]], "score": round(score, 6)}
            for doc_id, score in ranked_ids
        ]