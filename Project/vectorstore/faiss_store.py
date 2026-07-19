"""
Phase 3 — FAISS Vector Store.

Flat (exact) inner-product index over L2-normalised embeddings,
which is equivalent to maximum cosine similarity search.
Index and metadata are persisted to disk so they survive restarts.
"""

import json
import logging
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional

import faiss
import numpy as np

import config

logger = logging.getLogger(__name__)

_INDEX_FILE = "faiss.index"
_META_FILE = "faiss_meta.pkl"
_CFG_FILE = "faiss_cfg.json"


class FAISSStore:
    """
    FAISS-backed vector store for fast cosine-similarity retrieval.

    Normalises all vectors to unit length so inner-product == cosine similarity.
    """

    def __init__(
        self,
        dimension: int,
        persist_directory: Optional[str] = None,
    ):
        self.dimension = dimension
        self.persist_dir = Path(persist_directory or str(config.FAISS_DIR))
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self._index_path = self.persist_dir / _INDEX_FILE
        self._meta_path = self.persist_dir / _META_FILE
        self._cfg_path = self.persist_dir / _CFG_FILE

        self._index: Optional[faiss.IndexFlatIP] = None
        self._metadata: List[Dict[str, Any]] = []
        self._texts: List[str] = []

        self._load_or_create()

    # ──────────────────────────────────────────────────────────────────────────
    # Persistence
    # ──────────────────────────────────────────────────────────────────────────

    def _load_or_create(self) -> None:
        if (
            self._index_path.exists()
            and self._meta_path.exists()
            and self._cfg_path.exists()
        ):
            saved_dim = json.loads(self._cfg_path.read_text())["dimension"]
            if saved_dim == self.dimension:
                self._index = faiss.read_index(str(self._index_path))
                with open(self._meta_path, "rb") as f:
                    payload = pickle.load(f)
                self._metadata = payload["metadata"]
                self._texts = payload["texts"]
                logger.info(
                    f"FAISS index loaded from disk — "
                    f"vectors={self._index.ntotal}, dim={self.dimension}"
                )
                return
            logger.warning(
                f"FAISS dimension mismatch (saved={saved_dim}, "
                f"requested={self.dimension}). Creating fresh index."
            )

        self._index = faiss.IndexFlatIP(self.dimension)
        self._metadata = []
        self._texts = []
        logger.info(f"New FAISS IndexFlatIP created (dim={self.dimension})")

    def save(self) -> None:
        faiss.write_index(self._index, str(self._index_path))
        with open(self._meta_path, "wb") as f:
            pickle.dump({"metadata": self._metadata, "texts": self._texts}, f)
        self._cfg_path.write_text(json.dumps({"dimension": self.dimension}))
        logger.debug(
            f"FAISS index saved — vectors={self._index.ntotal}, "
            f"path={self.persist_dir}"
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Write
    # ──────────────────────────────────────────────────────────────────────────

    def add_documents(
        self,
        chunks: List[Dict[str, Any]],
        embeddings: np.ndarray,
    ) -> int:
        """
        Add chunks + precomputed embeddings to the FAISS index.

        Vectors are L2-normalised in place before indexing.
        """
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have equal length")

        vecs = embeddings.astype(np.float32).copy()
        faiss.normalize_L2(vecs)

        self._index.add(vecs)

        for chunk in chunks:
            self._texts.append(chunk["text"])
            self._metadata.append(_make_metadata(chunk))

        self.save()
        logger.info(f"Added {len(chunks)} vectors to FAISS (total={self._index.ntotal})")
        return len(chunks)

    # ──────────────────────────────────────────────────────────────────────────
    # Query
    # ──────────────────────────────────────────────────────────────────────────

    def query(
        self,
        query_embedding: np.ndarray,
        top_k: int = config.TOP_K,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve top-K chunks by cosine similarity.

        Returns a list of result dicts (same schema as ChromaStore.query).
        """
        if self._index.ntotal == 0:
            logger.warning("FAISS index is empty — returning no results")
            return []

        q = query_embedding.astype(np.float32).copy().reshape(1, -1)
        faiss.normalize_L2(q)

        k = min(top_k, self._index.ntotal)
        scores, indices = self._index.search(q, k)

        results: List[Dict[str, Any]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            meta = self._metadata[idx]
            results.append(
                {
                    "chunk_id": meta.get("chunk_id", str(idx)),
                    "text": self._texts[idx],
                    "score": round(float(score), 4),
                    "source": meta.get("source", ""),
                    "source_path": meta.get("source_path", ""),
                    "page_number": meta.get("page_number", 0),
                    "chunk_index": meta.get("chunk_index", 0),
                }
            )
        return results

    def similarity_search(
        self, query_embedding: np.ndarray, top_k: int = config.TOP_K
    ) -> List[Dict[str, Any]]:
        return self.query(query_embedding, top_k=top_k)

    # ──────────────────────────────────────────────────────────────────────────
    # Admin
    # ──────────────────────────────────────────────────────────────────────────

    def count(self) -> int:
        return self._index.ntotal if self._index else 0

    def reset(self) -> None:
        self._index = faiss.IndexFlatIP(self.dimension)
        self._metadata = []
        self._texts = []
        self.save()
        logger.warning("FAISS index reset.")

    def list_sources(self) -> List[str]:
        sources = {m.get("source", "") for m in self._metadata}
        return sorted(filter(None, sources))


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _make_metadata(chunk: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "chunk_id": chunk.get("chunk_id", ""),
        "source": str(chunk.get("source", "")),
        "source_path": str(chunk.get("source_path", "")),
        "page_number": int(chunk.get("page_number", 0)),
        "chunk_index": int(chunk.get("chunk_index", 0)),
        "local_chunk_index": int(chunk.get("local_chunk_index", 0)),
    }
