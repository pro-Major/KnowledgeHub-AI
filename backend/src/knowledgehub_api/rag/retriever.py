"""
RAG Step 5 — Retrieval.

Three modes:
  - "vector"  : semantic similarity only (Ollama embed + Chroma cosine)
  - "bm25"    : keyword/lexical only (rank_bm25 over the same chunks)
  - "hybrid"  : both, fused via Reciprocal Rank Fusion (RRF)

RRF recap:
  For each ranker, each doc gets score 1/(rrf_k + rank). Add across rankers.
  Robust — tolerates scores being on different scales (which is our case:
  cosine distance vs BM25 raw score).
"""

import re
from dataclasses import dataclass
from typing import Any, Literal

from rank_bm25 import BM25Okapi

from knowledgehub_api.config import settings
from knowledgehub_api.logging_setup import get_logger, timed
from knowledgehub_api.rag.vectorstore import get_vectorstore


log = get_logger("rag.retriever")

Mode = Literal["vector", "bm25", "hybrid"]


@dataclass
class RetrievedChunk:
    text: str
    metadata: dict[str, Any]
    score: float  # mode-specific; for hybrid this is the RRF score


# ---------- shared helpers ----------


_TOKEN_RE = re.compile(r"\w+")


def _tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower())]


def _chunk_id(meta: dict) -> str:
    """Stable id across vector + BM25 hits: {doc_id}:{chunk_index}"""
    return f"{meta.get('document_id','?')}:{meta.get('chunk_index','?')}"


# ---------- BM25 in-memory index (cached, invalidated on ingest/delete) ----------


_bm25_cache: dict[str, Any] = {"count": -1, "bm25": None, "texts": [], "metas": [], "ids": []}


def invalidate_bm25_cache() -> None:
    """Called after ingest / delete so the BM25 index rebuilds on next query."""
    _bm25_cache["count"] = -1
    _bm25_cache["bm25"] = None
    log.info("[RAG:BM25] cache invalidated")


def _get_bm25():
    store = get_vectorstore()
    count = store._collection.count()
    if _bm25_cache["bm25"] is not None and _bm25_cache["count"] == count:
        return _bm25_cache

    log.info(f"[RAG:BM25] rebuilding index for {count} chunk(s)")
    with timed(log, "[RAG:BM25]", "load corpus + tokenize + fit"):
        got = store._collection.get(include=["documents", "metadatas"])
        texts = got.get("documents") or []
        metas = got.get("metadatas") or []
        ids = got.get("ids") or []
        tokenized = [_tokenize(t) for t in texts]
        bm25 = BM25Okapi(tokenized) if tokenized else None

    _bm25_cache.update({"count": count, "bm25": bm25, "texts": texts, "metas": metas, "ids": ids})
    return _bm25_cache


# ---------- per-mode search ----------


def _vector_search(query: str, k: int) -> list[tuple[str, str, dict, float]]:
    """Returns list of (chunk_id, text, metadata, cosine_distance). Lower=closer."""
    hits = get_vectorstore().similarity_search_with_score(query, k=k)
    return [(_chunk_id(doc.metadata), doc.page_content, doc.metadata, float(score)) for doc, score in hits]


def _bm25_search(query: str, k: int) -> list[tuple[str, str, dict, float]]:
    """Returns list of (chunk_id, text, metadata, bm25_score). Higher=better."""
    cache = _get_bm25()
    bm25 = cache["bm25"]
    if bm25 is None:
        return []
    scores = bm25.get_scores(_tokenize(query))
    order = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
    return [
        (cache["ids"][i], cache["texts"][i], cache["metas"][i], float(scores[i]))
        for i in order
        if scores[i] > 0  # drop zero-overlap hits — pure noise
    ]


def _rrf_fuse(
    rankings: list[list[tuple[str, str, dict, float]]],
    k: int,
    rrf_k: int,
) -> list[tuple[str, str, dict, float]]:
    """
    Reciprocal Rank Fusion.
    Each ranking contributes 1/(rrf_k + rank) to every doc it ranks.
    """
    scores: dict[str, float] = {}
    bags: dict[str, tuple[str, dict]] = {}
    for ranking in rankings:
        for rank, (cid, text, meta, _) in enumerate(ranking):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
            bags.setdefault(cid, (text, meta))
    top = sorted(scores.items(), key=lambda kv: -kv[1])[:k]
    return [(cid, bags[cid][0], bags[cid][1], score) for cid, score in top]


# ---------- public API ----------


def retrieve(query: str, k: int = 4, mode: Mode | None = None) -> list[RetrievedChunk]:
    mode = (mode or settings.retrieval_mode).lower()  # type: ignore[assignment]
    log.info(f"[RAG:RETRIEVE] mode={mode} k={k} query='{query[:80]}'")

    if mode == "vector":
        with timed(log, "[RAG:RETRIEVE]", "vector only"):
            hits = _vector_search(query, k=k)

    elif mode == "bm25":
        with timed(log, "[RAG:RETRIEVE]", "bm25 only"):
            hits = _bm25_search(query, k=k)

    elif mode == "hybrid":
        # Pull more candidates per branch than final k, so fusion has room to work.
        per_branch = max(k * 4, 10)
        with timed(log, "[RAG:RETRIEVE]", "vector branch"):
            v = _vector_search(query, k=per_branch)
        with timed(log, "[RAG:RETRIEVE]", "bm25 branch"):
            b = _bm25_search(query, k=per_branch)
        log.info(f"[RAG:RETRIEVE] vector={len(v)} bm25={len(b)}  → RRF fuse")
        hits = _rrf_fuse([v, b], k=k, rrf_k=settings.rrf_k)

    else:
        raise ValueError(f"unknown retrieval mode: {mode}")

    results = [RetrievedChunk(text=t, metadata=m, score=s) for _, t, m, s in hits]
    for i, r in enumerate(results):
        src = r.metadata.get("source", "?")
        page = r.metadata.get("page")
        ci = r.metadata.get("chunk_index")
        log.info(
            f"[RAG:RETRIEVE]   hit {i+1}: score={r.score:.4f} "
            f"source='{src}' page={page} chunk_index={ci}"
        )
    return results
