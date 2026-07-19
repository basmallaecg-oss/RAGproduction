"""Tests for the hybrid retrieval pipeline (Phase 5)."""

from typing import List, Dict, Any
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from rag.retrieval import HybridRetriever, _reciprocal_rank_fusion


# ─── Fixtures ─────────────────────────────────────────────────────────────────


@pytest.fixture
def mock_vector_store():
    store = MagicMock()
    store.count.return_value = 10
    store.query.return_value = [
        {
            "chunk_id": f"chunk_{i}",
            "text": f"Tourism content about destination {i}. " * 10,
            "score": 0.9 - i * 0.1,
            "source": "test.pdf",
            "source_path": "/tmp/test.pdf",
            "page_number": i + 1,
            "chunk_index": i,
        }
        for i in range(5)
    ]
    return store


@pytest.fixture
def mock_embedding_model():
    em = MagicMock()
    em.model_name = "BAAI/bge-large-en-v1.5"
    em.embed_query.return_value = np.random.rand(1024).astype(np.float32)
    return em


@pytest.fixture
def sample_chunks() -> List[Dict[str, Any]]:
    return [
        {
            "text": f"The Pyramids of Giza are located in Egypt. Document {i}.",
            "chunk_id": f"id_{i}",
            "page_number": i,
            "source": "egypt.pdf",
            "source_path": "/data/egypt.pdf",
            "chunk_index": i,
        }
        for i in range(20)
    ]


# ─── Tests ────────────────────────────────────────────────────────────────────


class TestHybridRetriever:
    def test_retrieve_returns_results(self, mock_vector_store, mock_embedding_model, sample_chunks):
        retriever = HybridRetriever(
            vector_store=mock_vector_store,
            corpus_chunks=sample_chunks,
            embedding_model=mock_embedding_model,
        )
        results = retriever.retrieve_documents("Where are the Pyramids?", top_k=5)
        assert len(results) > 0
        assert all("text" in r for r in results)

    def test_rerank_returns_top_k(self, mock_vector_store, mock_embedding_model, sample_chunks):
        retriever = HybridRetriever(
            vector_store=mock_vector_store,
            corpus_chunks=sample_chunks,
            embedding_model=mock_embedding_model,
        )
        docs = mock_vector_store.query.return_value
        reranked = retriever.rerank_documents("Pyramids", docs, top_k=3)
        assert len(reranked) <= 3

    def test_bm25_built_on_corpus(self, mock_vector_store, mock_embedding_model, sample_chunks):
        retriever = HybridRetriever(
            vector_store=mock_vector_store,
            corpus_chunks=sample_chunks,
            embedding_model=mock_embedding_model,
        )
        assert retriever._bm25 is not None

    def test_compress_context_fits_budget(self, mock_vector_store, mock_embedding_model, sample_chunks):
        retriever = HybridRetriever(
            vector_store=mock_vector_store,
            corpus_chunks=sample_chunks,
            embedding_model=mock_embedding_model,
        )
        docs = [{"text": "A" * 1000, "score": 0.9, "source": "x.pdf", "page_number": 1}]
        compressed = retriever.compress_context("query", docs, max_tokens=100)
        total_chars = sum(len(d["text"]) for d in compressed)
        assert total_chars <= 100 * 4 + 10  # small buffer for the ellipsis


class TestRRF:
    def test_rrf_merges_lists(self):
        list1 = [
            {"chunk_id": "a", "text": "doc a", "score": 0.9},
            {"chunk_id": "b", "text": "doc b", "score": 0.8},
        ]
        list2 = [
            {"chunk_id": "b", "text": "doc b", "score": 0.7},
            {"chunk_id": "c", "text": "doc c", "score": 0.6},
        ]
        merged = _reciprocal_rank_fusion([list1, list2])
        ids = [d["chunk_id"] for d in merged]
        assert "a" in ids and "b" in ids and "c" in ids

    def test_rrf_top_doc_has_highest_score(self):
        list1 = [{"chunk_id": "winner", "text": "best doc", "score": 0.99}]
        list2 = [{"chunk_id": "winner", "text": "best doc", "score": 0.99}]
        merged = _reciprocal_rank_fusion([list1, list2])
        assert merged[0]["chunk_id"] == "winner"
