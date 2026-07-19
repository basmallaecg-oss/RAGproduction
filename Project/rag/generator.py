"""
Phase 5 / 7 / 8 — RAG Generator & Model Registry.

Ties together retrieval and LLM generation into the full RAG answer pipeline.
Implements Phase 7's model registry for runtime model switching.

Public API:
  ModelRegistry  — singleton holding loaded models
  RAGGenerator   — build_prompt() + generate_answer()
"""

import logging
import threading
from typing import List, Dict, Any, Optional

import config

logger = logging.getLogger(__name__)


# ─── Model Registry (Phase 7) ─────────────────────────────────────────────────


class ModelRegistry:
    """
    Thread-safe singleton registry that lazily loads LLM models on demand
    and keeps them in memory for subsequent requests.

    Supports runtime switching between any model in config.LLM_MODELS.
    """

    _instance: Optional["ModelRegistry"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "ModelRegistry":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._models: Dict[str, Any] = {}
                cls._instance._current_model_name: str = config.DEFAULT_LLM_MODEL
        return cls._instance

    # ──────────────────────────────────────────────────────────────────────────

    def get_model(self, model_name: Optional[str] = None):
        """Return a loaded model instance (loading it if necessary)."""
        name = model_name or self._current_model_name

        if name not in config.LLM_MODELS:
            raise ValueError(
                f"Unknown model '{name}'. Available: {list(config.LLM_MODELS)}"
            )

        with self._lock:
            if name not in self._models:
                self._models[name] = self._load(name)

        return self._models[name]

    def switch_model(self, model_name: str) -> Dict[str, Any]:
        """
        Change the active model.  Loads it if not already cached.

        Returns model metadata dict.
        """
        if model_name not in config.LLM_MODELS:
            raise ValueError(f"Unknown model '{model_name}'")

        # Eager-load to surface errors now rather than at query time
        self.get_model(model_name)

        prev = self._current_model_name
        self._current_model_name = model_name
        logger.info(f"Model switched: {prev} → {model_name}")

        return {
            "previous_model": prev,
            "current_model": model_name,
            **config.LLM_MODELS[model_name],
        }

    @property
    def current_model_name(self) -> str:
        return self._current_model_name

    def list_models(self) -> List[Dict[str, Any]]:
        """Return metadata for all registered models plus loaded status."""
        result = []
        for name, meta in config.LLM_MODELS.items():
            result.append(
                {
                    "name": name,
                    "loaded": name in self._models,
                    "active": name == self._current_model_name,
                    **meta,
                }
            )
        return result

    def unload_model(self, model_name: str) -> None:
        """Release a loaded model from memory (useful for GPU memory management)."""
        with self._lock:
            if model_name in self._models:
                del self._models[model_name]
                logger.info(f"Model '{model_name}' unloaded from registry")

    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _load(model_name: str):
        provider = config.LLM_MODELS[model_name]["provider"]
        logger.info(f"Loading model: {model_name} (provider={provider})")

        if provider == "openai":
            from models.openai_loader import OpenAIModel
            return OpenAIModel(model_name)

        if provider == "qwen":
            from models.qwen_loader import QwenModel
            return QwenModel(model_name)

        raise ValueError(f"Unsupported provider: {provider}")


# ─── Shared registry instance ─────────────────────────────────────────────────
registry = ModelRegistry()


# ─── RAG Generator (Phase 5 / 8) ─────────────────────────────────────────────


class RAGGenerator:
    """
    Orchestrates the full RAG pipeline:
      retrieved_docs → build_prompt() → generate_answer() → response dict
    """

    def __init__(self, model_registry: Optional[ModelRegistry] = None):
        self.registry = model_registry or registry

    # ──────────────────────────────────────────────────────────────────────────
    # Prompt construction
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def build_prompt(
        question: str,
        documents: List[Dict[str, Any]],
        max_context_chars: int = config.MAX_CONTEXT_TOKENS * 4,
    ) -> str:
        """
        Build the RAG prompt by injecting retrieved context into the
        tourism system prompt template.

        Context is formatted as numbered source blocks for easy citation.
        """
        context_parts: List[str] = []
        total_chars = 0

        for i, doc in enumerate(documents, start=1):
            source = doc.get("source", "unknown")
            page = doc.get("page_number", "?")
            score = doc.get("rerank_score", doc.get("score", 0.0))
            header = f"[Source {i}: {source}, page {page}, relevance={score:.2f}]"
            block = f"{header}\n{doc['text']}"

            if total_chars + len(block) > max_context_chars:
                remaining = max_context_chars - total_chars
                if remaining > 100:
                    block = block[:remaining] + "…"
                    context_parts.append(block)
                break

            context_parts.append(block)
            total_chars += len(block)

        context = "\n\n".join(context_parts) if context_parts else "No context retrieved."

        return config.TOURISM_SYSTEM_PROMPT.format(
            context=context, question=question
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Generation
    # ──────────────────────────────────────────────────────────────────────────

    def generate_answer(
        self,
        question: str,
        documents: List[Dict[str, Any]],
        model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a grounded answer for the given question using the
        retrieved documents as context.

        Returns:
            {
                "question": str,
                "answer": str,
                "sources": [...],
                "model": str,
                "usage": {...}
            }
        """
        model = self.registry.get_model(model_name)
        prompt = self.build_prompt(question, documents)

        response = model.generate_answer(prompt=prompt)

        sources = _format_sources(documents)

        return {
            "question": question,
            "answer": response["answer"],
            "sources": sources,
            "model": response["model"],
            "usage": response.get("usage", {}),
            "retrieved_count": len(documents),
        }

    def answer_without_context(self, question: str, model_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Used when no relevant documents are found.
        Returns the canned 'not found' response without calling the LLM.
        """
        lang = _detect_language(question)
        if lang == "ar":
            answer = "لم أتمكن من العثور على هذه المعلومات في قاعدة بيانات السياحة."
        else:
            answer = "I could not find this information in the tourism database."

        return {
            "question": question,
            "answer": answer,
            "sources": [],
            "model": self.registry.current_model_name,
            "usage": {},
            "retrieved_count": 0,
        }


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _format_sources(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """De-duplicate and format source citations."""
    seen: set = set()
    sources: List[Dict[str, Any]] = []
    for doc in documents:
        key = (doc.get("source", ""), doc.get("page_number", 0))
        if key in seen:
            continue
        seen.add(key)
        sources.append(
            {
                "source": doc.get("source", ""),
                "page_number": doc.get("page_number", 0),
                "score": round(
                    float(doc.get("rerank_score", doc.get("score", 0.0))), 4
                ),
                "excerpt": doc["text"][:200] + ("…" if len(doc["text"]) > 200 else ""),
            }
        )
    return sources


def _detect_language(text: str) -> str:
    """
    Naive Arabic vs. English detector based on Unicode code points.
    Returns 'ar' if the majority of alphabetic characters are Arabic,
    otherwise 'en'.
    """
    arabic = sum(1 for c in text if "؀" <= c <= "ۿ")
    latin = sum(1 for c in text if c.isalpha() and c.isascii())
    return "ar" if arabic > latin else "en"
