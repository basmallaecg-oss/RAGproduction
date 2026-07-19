"""
Phase 3 — Embedding Models.

Wraps both OpenAI and HuggingFace (sentence-transformers) embedding models
behind a unified interface.  Supports batch encoding with the correct
query/passage prefixes required by BGE and E5 model families.
"""

import logging
from typing import List, Optional, Union

import numpy as np

import config

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """
    Unified embedding interface for OpenAI and HuggingFace models.

    Usage:
        em = EmbeddingModel("BAAI/bge-large-en-v1.5")
        vectors = em.embed_documents(["chunk 1", "chunk 2"])
        q_vec   = em.embed_query("Where is the Eiffel Tower?")
    """

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or config.DEFAULT_EMBEDDING_MODEL

        if self.model_name not in config.EMBEDDING_MODELS:
            raise ValueError(
                f"Unknown embedding model '{self.model_name}'. "
                f"Choose from: {list(config.EMBEDDING_MODELS)}"
            )

        self._cfg = config.EMBEDDING_MODELS[self.model_name]
        self.provider: str = self._cfg["provider"]
        self.dimension: int = self._cfg["dimension"]
        self._prefixes: dict = self._cfg.get("prefix", {"query": "", "passage": ""})

        self._model = None
        self._client = None
        self._load()

    # ──────────────────────────────────────────────────────────────────────────
    # Initialisation
    # ──────────────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        if self.provider == "openai":
            from openai import OpenAI
            self._client = OpenAI(api_key=config.OPENAI_API_KEY)
            logger.info(f"OpenAI embedding client ready: {self.model_name}")
        elif self.provider == "huggingface":
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading HF embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
            logger.info(f"HF embedding model loaded (dim={self.dimension})")
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    # ──────────────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────────────

    def embed_documents(self, texts: List[str]) -> np.ndarray:
        """
        Embed a list of document passages.
        Returns float32 ndarray of shape (N, dim).
        """
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        prefix = self._prefixes.get("passage", "")
        prefixed = [f"{prefix}{t}" for t in texts] if prefix else texts
        return self._encode(prefixed)

    def embed_query(self, query: str) -> np.ndarray:
        """
        Embed a single query string.
        Returns float32 ndarray of shape (dim,).
        """
        prefix = self._prefixes.get("query", "")
        prefixed = f"{prefix}{query}" if prefix else query
        vecs = self._encode([prefixed])
        return vecs[0]

    def embed_batch(
        self, texts: List[str], mode: str = "passage"
    ) -> np.ndarray:
        """Low-level batch embed with explicit mode ('query' or 'passage')."""
        prefix = self._prefixes.get(mode, "")
        prefixed = [f"{prefix}{t}" for t in texts] if prefix else texts
        return self._encode(prefixed)

    # ──────────────────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────────────────

    def _encode(self, texts: List[str]) -> np.ndarray:
        if self.provider == "openai":
            return self._encode_openai(texts)
        return self._encode_hf(texts)

    def _encode_openai(self, texts: List[str]) -> np.ndarray:
        max_batch = self._cfg.get("max_batch", 2048)
        all_embeddings: List[List[float]] = []

        for i in range(0, len(texts), max_batch):
            batch = texts[i : i + max_batch]
            response = self._client.embeddings.create(
                model=self.model_name, input=batch
            )
            all_embeddings.extend([e.embedding for e in response.data])

        return np.array(all_embeddings, dtype=np.float32)

    def _encode_hf(self, texts: List[str]) -> np.ndarray:
        max_batch = self._cfg.get("max_batch", 256)
        return self._model.encode(
            texts,
            batch_size=max_batch,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 64,
            convert_to_numpy=True,
        ).astype(np.float32)

    # ──────────────────────────────────────────────────────────────────────────
    # Convenience
    # ──────────────────────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"EmbeddingModel(name={self.model_name!r}, "
            f"provider={self.provider!r}, dim={self.dimension})"
        )


# ─── Module-level singleton cache ─────────────────────────────────────────────
_embedding_cache: dict = {}


def get_embedding_model(model_name: Optional[str] = None) -> EmbeddingModel:
    """Return a cached EmbeddingModel instance (loads once per process)."""
    key = model_name or config.DEFAULT_EMBEDDING_MODEL
    if key not in _embedding_cache:
        _embedding_cache[key] = EmbeddingModel(key)
    return _embedding_cache[key]
