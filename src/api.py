from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.chunker import chunk_verses, save_jsonl
from src.evaluator import compute_metrics, load_eval_queries
from src.retriever import TamilRetriever, load_records

app = FastAPI(title="Tamil Literature RAG Pipeline")

WEB_DIR = Path("web")
PROCESSED_DIR = Path("data/processed")
EVAL_FILE = Path("data/eval/manual_queries.jsonl")

# In-memory state for quick interactive testing
STATE = {
    "records": [],
    "retriever": None,
    "model": None,
}


class IngestRequest(BaseModel):
    work: str
    raw_text: str
    source: str = "User Input"
    licence: str = "Public Domain"
    default_section: str = "general"


class SearchRequest(BaseModel):
    query: str
    mode: str = "hybrid"  # "bm25", "vector", or "hybrid"
    top_k: int = 5


def _index_records(records: List[dict]) -> None:
    retriever = TamilRetriever(
        records,
        enable_vector=True,
        model=STATE["model"],
    )
    STATE["model"] = retriever.model  # save once, reuse forever
    STATE["records"] = records
    STATE["retriever"] = retriever


@app.get("/")
def home():
    return FileResponse(WEB_DIR / "index.html")


@app.post("/ingest")
def ingest_text(req: IngestRequest):
    verse_records = chunk_verses(
        raw_text=req.raw_text,
        work=req.work,
        source=req.source,
        licence=req.licence,
        default_section=req.default_section,
    )
    if not verse_records:
        raise HTTPException(status_code=400, detail="No numbered verses found in input.")

    out_path = PROCESSED_DIR / f"{req.work.lower().replace(' ', '_')}.jsonl"
    save_jsonl(verse_records, out_path)
    loaded = load_records(out_path)
    _index_records(loaded)
    return {
        "status": "ok",
        "work": req.work,
        "verses_indexed": len(loaded),
        "saved_to": str(out_path),
    }


@app.post("/ingest/file")
async def ingest_file(
    file: UploadFile = File(...),
    work: str = Form(...),
    source: str = Form("Uploaded File"),
    licence: str = Form("Public Domain"),
):
    if not file.filename.endswith((".txt", ".md")):
        raise HTTPException(status_code=400, detail="Only .txt and .md files are supported.")
    content = (await file.read()).decode("utf-8")
    return ingest_text(
        IngestRequest(work=work, raw_text=content, source=source, licence=licence)
    )


@app.post("/search")
def search(req: SearchRequest):
    retriever: Optional[TamilRetriever] = STATE["retriever"]
    if retriever is None:
        raise HTTPException(status_code=400, detail="Ingest a Tamil work first.")

    if req.mode == "bm25":
        results = retriever.search_bm25(req.query, top_k=req.top_k)
    elif req.mode == "vector":
        results = retriever.search_vector(req.query, top_k=req.top_k)
    else:
        results = retriever.search_hybrid(req.query, top_k=req.top_k)

    return {"query": req.query, "mode": req.mode, "results": results}


@app.get("/evaluate")
def evaluate(top_k: int = 5):
    retriever: Optional[TamilRetriever] = STATE["retriever"]
    if retriever is None:
        raise HTTPException(status_code=400, detail="Ingest a Tamil work first.")
    if not EVAL_FILE.exists():
        raise HTTPException(status_code=404, detail=f"{EVAL_FILE} not found.")

    queries = load_eval_queries(EVAL_FILE)
    return {
        "bm25": compute_metrics(retriever, queries, mode="bm25", top_k=top_k),
        "vector": compute_metrics(retriever, queries, mode="vector", top_k=top_k),
        "hybrid": compute_metrics(retriever, queries, mode="hybrid", top_k=top_k),
    }