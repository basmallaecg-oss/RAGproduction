"""
Phase 3 — ChromaDB Vector Store.

Persistent ChromaDB backend with full CRUD support.
Stores document chunks and retrieves the top-K nearest neighbours
using cosine similarity.
"""

import logging
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import chromadb
from chromadb.config import Settings
import numpy as np

import config

logger = logging.getLogger(__name__)


class ChromaStore:
    """
    ChromaDB wrapper for storing and querying document embeddings.

    All vectors are stored with their source metadata so results carry
    full citation information.
    """

    def __init__(
        self,
        collection_name: str = config.CHROMA_COLLECTION_NAME,
        persist_directory: Optional[str] = None,
    ):
        self.collection_name = collection_name
        self.persist_dir = persist_directory or str(config.CHROMA_DIR)

        self._client = chromadb.PersistentClient(
            path=self.persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            f"ChromaDB ready — collection='{collection_name}', "
            f"path='{self.persist_dir}', "
            f"docs={self._collection.count()}"
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Write operations
    # ──────────────────────────────────────────────────────────────────────────

    def add_documents(
        self,
        chunks: List[Dict[str, Any]],
        embeddings: np.ndarray,
    ) -> int:
        """
        Upsert chunks + precomputed embeddings into the collection.

        Args:
            chunks: list of chunk dicts with at minimum 'text' and 'chunk_id'.
            embeddings: float32 array of shape (N, dim).

        Returns:
            Number of documents successfully added.
        """
        if len(chunks) != len(embeddings):
            raise ValueError(
                f"chunks ({len(chunks)}) and embeddings ({len(embeddings)}) "
                "must have the same length"
            )

        ids = [c.get("chunk_id") or str(uuid.uuid4()) for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [_make_metadata(c) for c in chunks]
        embedding_list = embeddings.tolist()

        BATCH = 500
        added = 0
        for i in range(0, len(ids), BATCH):
            self._collection.upsert(
                ids=ids[i : i + BATCH],
                embeddings=embedding_list[i : i + BATCH],
                documents=documents[i : i + BATCH],
                metadatas=metadatas[i : i + BATCH],
            )
            added += len(ids[i : i + BATCH])

        logger.info(f"Upserted {added} chunks into ChromaDB collection '{self.collection_name}'")
        return added

    # ──────────────────────────────────────────────────────────────────────────
    # Query operations
    # ──────────────────────────────────────────────────────────────────────────

    def query(
        self,
        query_embedding: np.ndarray,
        top_k: int = config.TOP_K,
        where: Optional[Dict] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve the top-K most similar chunks.

        Returns a list of result dicts:
          {text, chunk_id, score, page_number, source, …}
        """
        results = self._collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(top_k, self._collection.count() or 1),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        return _parse_chroma_results(results)

    def similarity_search(
        self, query_embedding: np.ndarray, top_k: int = config.TOP_K
    ) -> List[Dict[str, Any]]:
        """Alias for query() — matches the retriever interface."""
        return self.query(query_embedding, top_k=top_k)

    # ──────────────────────────────────────────────────────────────────────────
    # Admin
    # ──────────────────────────────────────────────────────────────────────────

    def count(self) -> int:
        return self._collection.count()

    def reset(self) -> None:
        """Delete and recreate the collection (irreversible!)."""
        self._client.delete_collection(self.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.warning(f"ChromaDB collection '{self.collection_name}' reset.")

    def list_sources(self) -> List[str]:
        """Return unique source filenames stored in the collection."""
        if self._collection.count() == 0:
            return []
        results = self._collection.get(include=["metadatas"])
        sources = {m.get("source", "") for m in results["metadatas"]}
        return sorted(filter(None, sources))


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_metadata(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Extract serialisable metadata fields from a chunk dict."""
    return {
        "source": str(chunk.get("source", "")),
        "source_path": str(chunk.get("source_path", "")),
        "page_number": int(chunk.get("page_number", 0)),
        "chunk_index": int(chunk.get("chunk_index", 0)),
        "local_chunk_index": int(chunk.get("local_chunk_index", 0)),
        "char_start": int(chunk.get("char_start", 0)),
        "char_end": int(chunk.get("char_end", 0)),
    }


def _parse_chroma_results(results: Dict) -> List[Dict[str, Any]]:
    """Convert raw ChromaDB query output to a clean list of result dicts."""
    parsed: List[Dict[str, Any]] = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    for cid, doc, meta, dist in zip(ids, docs, metas, dists):
        score = 1.0 - dist  # cosine distance → cosine similarity
        parsed.append(
            {
                "chunk_id": cid,
                "text": doc,
                "score": round(float(score), 4),
                "source": meta.get("source", ""),
                "source_path": meta.get("source_path", ""),
                "page_number": meta.get("page_number", 0),
                "chunk_index": meta.get("chunk_index", 0),
            }
        )
    return parsed
