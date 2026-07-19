"""
Phase 5 — Hybrid RAG Retrieval Pipeline.

Workflow:
  query → BM25 sparse + dense embedding search
        → Reciprocal Rank Fusion (RRF)
        → Cross-encoder reranking
        → Context compression
        → ranked doc list ready for prompt construction

Public API:
  HybridRetriever.retrieve_documents(query, top_k)
  HybridRetriever.rerank_documents(query, docs, top_k)
"""

import logging
import math
from typing import List, Dict, Any, Optional, Tuple

import numpy as np

import config
from rag.embeddings import get_embedding_model

logger = logging.getLogger(__name__)


# ─── Reranker (lazy singleton) ────────────────────────────────────────────────

_reranker_model = None


def _get_reranker():
    global _reranker_model
    if _reranker_model is None and config.ENABLE_RERANKING:
        try:
            from sentence_transformers import CrossEncoder

            logger.info(f"Loading reranker: {config.RERANKER_MODEL}")
            _reranker_model = CrossEncoder(config.RERANKER_MODEL)
            logger.info("Cross-encoder reranker loaded")
        except Exception as exc:
            logger.warning(f"Could not load reranker ({exc}). Skipping reranking.")
            _reranker_model = None
    return _reranker_model


# ─── Hybrid Retriever ─────────────────────────────────────────────────────────


class HybridRetriever:
    """
    Combines BM25 sparse retrieval and dense vector retrieval via
    Reciprocal Rank Fusion, then optionally re-ranks with a cross-encoder.
    """

    def __init__(
        self,
        vector_store,
        corpus_chunks: Optional[List[Dict[str, Any]]] = None,
        embedding_model=None,
        bm25_weight: float = config.BM25_WEIGHT,
        dense_weight: float = config.DENSE_WEIGHT,
    ):
        """
        Args:
            vector_store: ChromaStore or FAISSStore instance.
            corpus_chunks: All chunks (for BM25 index). Pass None to disable BM25.
            embedding_model: EmbeddingModel instance; uses default if None.
            bm25_weight: RRF weight for BM25 scores.
            dense_weight: RRF weight for dense scores.
        """
        self.vector_store = vector_store
        self.embedding_model = embedding_model or get_embedding_model()
        self.bm25_weight = bm25_weight
        self.dense_weight = dense_weight

        self._bm25 = None
        self._corpus_texts: List[str] = []
        self._corpus_chunks: List[Dict[str, Any]] = []

        if corpus_chunks:
            self._build_bm25(corpus_chunks)

    # ──────────────────────────────────────────────────────────────────────────
    # BM25 index
    # ──────────────────────────────────────────────────────────────────────────

    def _build_bm25(self, chunks: List[Dict[str, Any]]) -> None:
        try:
            from rank_bm25 import BM25Okapi
        except ImportError:
            logger.warning("rank_bm25 not installed — BM25 disabled")
            return

        self._corpus_chunks = chunks
        self._corpus_texts = [c["text"] for c in chunks]
        tokenized = [t.lower().split() for t in self._corpus_texts]
        self._bm25 = BM25Okapi(tokenized)
        logger.info(f"BM25 index built with {len(chunks)} documents")

    def update_corpus(self, chunks: List[Dict[str, Any]]) -> None:
        """Rebuild the BM25 index with a new corpus."""
        self._build_bm25(chunks)

    # ──────────────────────────────────────────────────────────────────────────
    # Retrieval
    # ──────────────────────────────────────────────────────────────────────────

    def retrieve_documents(
        self,
        query: str,
        top_k: int = config.TOP_K,
        rerank_top_k: int = config.RERANK_TOP_K,
        use_reranking: bool = config.ENABLE_RERANKING,
    ) -> List[Dict[str, Any]]:
        """
        Full retrieval pipeline: hybrid search → (rerank) → return top docs.

        Args:
            query: Natural-language query string.
            top_k: Number of candidates to fetch from each retriever.
            rerank_top_k: Final number of docs after reranking.

        Returns:
            Ranked list of result dicts with text, score, source, page_number.
        """
        # 1. Dense retrieval
        q_vec = self.embedding_model.embed_query(query)
        dense_results = self.vector_store.query(q_vec, top_k=top_k)

        # 2. BM25 sparse retrieval (if available)
        bm25_results: List[Dict[str, Any]] = []
        if self._bm25 is not None:
            bm25_results = self._bm25_retrieve(query, top_k=top_k)

        # 3. Fuse results with RRF
        if bm25_results:
            fused = _reciprocal_rank_fusion(
                [dense_results, bm25_results],
                weights=[self.dense_weight, self.bm25_weight],
            )
        else:
            fused = dense_results

        # 4. Optional cross-encoder reranking
        if use_reranking and len(fused) > 1:
            fused = self.rerank_documents(query, fused, top_k=rerank_top_k)
        else:
            fused = fused[:rerank_top_k]

        logger.info(
            f"Retrieval: dense={len(dense_results)}, bm25={len(bm25_results)}, "
            f"after_fusion={len(fused[:rerank_top_k])}"
        )
        return fused

    def _bm25_retrieve(
        self, query: str, top_k: int
    ) -> List[Dict[str, Any]]:
        """Return top-K BM25 results in the same dict schema as dense results."""
        scores = self._bm25.get_scores(query.lower().split())
        top_indices = np.argsort(scores)[::-1][:top_k]

        results: List[Dict[str, Any]] = []
        max_score = float(scores[top_indices[0]]) if len(top_indices) > 0 else 1.0
        for idx in top_indices:
            if scores[idx] <= 0:
                break
            chunk = self._corpus_chunks[idx]
            results.append(
                {
                    "chunk_id": chunk.get("chunk_id", str(idx)),
                    "text": chunk["text"],
                    "score": float(scores[idx]) / max(max_score, 1e-9),
                    "source": chunk.get("source", ""),
                    "source_path": chunk.get("source_path", ""),
                    "page_number": chunk.get("page_number", 0),
                    "chunk_index": chunk.get("chunk_index", idx),
                }
            )
        return results

    # ──────────────────────────────────────────────────────────────────────────
    # Reranking
    # ──────────────────────────────────────────────────────────────────────────

    def rerank_documents(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = config.RERANK_TOP_K,
    ) -> List[Dict[str, Any]]:
        """
        Re-score documents using a cross-encoder and return the top-K.

        Falls back to original order if the reranker is unavailable.
        """
        reranker = _get_reranker()
        if reranker is None or not documents:
            return documents[:top_k]

        pairs = [(query, d["text"]) for d in documents]
        try:
            cross_scores = reranker.predict(pairs)
        except Exception as exc:
            logger.warning(f"Reranker inference failed ({exc}). Using original order.")
            return documents[:top_k]

        ranked = sorted(
            zip(cross_scores, documents),
            key=lambda x: x[0],
            reverse=True,
        )
        result = []
        for score, doc in ranked[:top_k]:
            doc = doc.copy()
            doc["rerank_score"] = round(float(score), 4)
            result.append(doc)

        return result

    # ──────────────────────────────────────────────────────────────────────────
    # Context compression
    # ──────────────────────────────────────────────────────────────────────────

    def compress_context(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        max_tokens: int = config.MAX_CONTEXT_TOKENS,
    ) -> List[Dict[str, Any]]:
        """
        Truncate context to fit within a token budget while preserving
        the most relevant chunks (ranked by score).

        Simple character-based proxy: 1 token ≈ 4 characters (English).
        """
        char_budget = max_tokens * 4
        compressed: List[Dict[str, Any]] = []
        used = 0

        for doc in documents:
            text_len = len(doc["text"])
            if used + text_len > char_budget:
                remaining = char_budget - used
                if remaining > 200:
                    doc = doc.copy()
                    doc["text"] = doc["text"][:remaining] + "…"
                    compressed.append(doc)
                break
            compressed.append(doc)
            used += text_len

        return compressed


# ─── Reciprocal Rank Fusion ───────────────────────────────────────────────────


def _reciprocal_rank_fusion(
    result_lists: List[List[Dict[str, Any]]],
    weights: Optional[List[float]] = None,
    k: int = 60,
) -> List[Dict[str, Any]]:
    """
    Merge multiple ranked lists via Reciprocal Rank Fusion.

    RRF score = Σ  weight_i / (k + rank_i)
    """
    if weights is None:
        weights = [1.0] * len(result_lists)

    rrf_scores: Dict[str, float] = {}
    doc_map: Dict[str, Dict[str, Any]] = {}

    for results, weight in zip(result_lists, weights):
        for rank, doc in enumerate(results, start=1):
            cid = doc.get("chunk_id") or doc["text"][:64]
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + weight / (k + rank)
            if cid not in doc_map:
                doc_map[cid] = doc

    sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)
    merged: List[Dict[str, Any]] = []
    for cid in sorted_ids:
        doc = doc_map[cid].copy()
        doc["rrf_score"] = round(rrf_scores[cid], 6)
        doc["score"] = doc["rrf_score"]
        merged.append(doc)

    return merged
