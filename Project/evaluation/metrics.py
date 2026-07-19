"""
Phase 9 — RAG Evaluation Metrics.

Metrics:
  - Faithfulness      : fraction of answer claims supported by retrieved context
  - Context Precision : fraction of retrieved chunks that are relevant
  - Context Recall    : fraction of relevant information that was retrieved
  - Answer Relevancy  : semantic similarity between question and answer

All scores are normalised to [0, 1].  Higher is better.
"""

from __future__ import annotations

import logging
import re
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


# ─── Faithfulness ─────────────────────────────────────────────────────────────


def compute_faithfulness(
    answer: str,
    retrieved_contexts: List[str],
    ngram_size: int = 3,
) -> float:
    """
    Measure what fraction of answer n-grams appear in the retrieved context.

    A high faithfulness score means the answer is grounded in the retrieved
    documents and is not hallucinated.

    Args:
        answer: Generated answer text.
        retrieved_contexts: List of retrieved chunk texts.
        ngram_size: Size of character n-grams to use as 'claims'.

    Returns:
        Score in [0, 1].
    """
    if not answer or not retrieved_contexts:
        return 0.0

    full_context = " ".join(retrieved_contexts).lower()
    answer_lower = answer.lower()

    # Split answer into sentences and check each against context
    sentences = _split_sentences(answer_lower)
    if not sentences:
        return 0.0

    supported = 0
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) < 10:
            continue
        # Use overlap of 5-grams as a proxy for "supported"
        answer_ngrams = _char_ngrams(sentence, ngram_size)
        if not answer_ngrams:
            continue
        context_ngrams = _char_ngrams(full_context, ngram_size)
        overlap = answer_ngrams & context_ngrams
        if len(overlap) / len(answer_ngrams) > 0.4:
            supported += 1

    sentences = [s for s in sentences if len(s.strip()) >= 10]
    if not sentences:
        return 1.0  # trivially faithful if no checkable sentences

    return round(supported / len(sentences), 4)


# ─── Context Precision ────────────────────────────────────────────────────────


def compute_context_precision(
    retrieved_contexts: List[str],
    ground_truth_answer: str,
    threshold: float = 0.3,
) -> float:
    """
    Fraction of retrieved chunks that overlap with the ground truth answer.

    A high precision means the retriever is not pulling in irrelevant noise.

    Args:
        retrieved_contexts: Texts of the retrieved chunks.
        ground_truth_answer: The ideal / reference answer.
        threshold: Minimum token overlap ratio to count as 'relevant'.

    Returns:
        Score in [0, 1].
    """
    if not retrieved_contexts or not ground_truth_answer:
        return 0.0

    gt_tokens = set(ground_truth_answer.lower().split())
    if not gt_tokens:
        return 0.0

    relevant = 0
    for ctx in retrieved_contexts:
        ctx_tokens = set(ctx.lower().split())
        if not ctx_tokens:
            continue
        overlap = len(gt_tokens & ctx_tokens) / len(gt_tokens)
        if overlap >= threshold:
            relevant += 1

    return round(relevant / len(retrieved_contexts), 4)


# ─── Context Recall ───────────────────────────────────────────────────────────


def compute_context_recall(
    retrieved_contexts: List[str],
    ground_truth_answer: str,
    ngram_n: int = 2,
) -> float:
    """
    Fraction of ground-truth answer n-grams that appear in retrieved context.

    A high recall means the retriever found the information needed to answer.

    Args:
        retrieved_contexts: Texts of the retrieved chunks.
        ground_truth_answer: The ideal / reference answer.
        ngram_n: Word n-gram size.

    Returns:
        Score in [0, 1].
    """
    if not retrieved_contexts or not ground_truth_answer:
        return 0.0

    full_context = " ".join(retrieved_contexts).lower()
    gt = ground_truth_answer.lower()

    gt_ngrams = _word_ngrams(gt, ngram_n)
    if not gt_ngrams:
        return 0.0

    ctx_ngrams = _word_ngrams(full_context, ngram_n)
    found = gt_ngrams & ctx_ngrams

    return round(len(found) / len(gt_ngrams), 4)


# ─── Answer Relevancy ─────────────────────────────────────────────────────────


def compute_answer_relevancy(
    question: str,
    answer: str,
    embedding_fn=None,
) -> float:
    """
    Semantic similarity between the question and the generated answer.

    Uses cosine similarity of embeddings.  Falls back to token-overlap
    if no embedding function is supplied.

    Args:
        question: The original question.
        answer: The generated answer.
        embedding_fn: Callable(texts) -> np.ndarray, optional.

    Returns:
        Score in [0, 1].
    """
    if not question or not answer:
        return 0.0

    if embedding_fn is not None:
        try:
            vecs = embedding_fn([question, answer])
            sim = cosine_similarity(vecs[0:1], vecs[1:2])[0][0]
            return round(float(np.clip(sim, 0.0, 1.0)), 4)
        except Exception as exc:
            logger.warning(f"Embedding-based relevancy failed: {exc}. Falling back.")

    # Fallback: Jaccard similarity on tokens
    q_tokens = set(question.lower().split())
    a_tokens = set(answer.lower().split())
    if not q_tokens or not a_tokens:
        return 0.0
    jaccard = len(q_tokens & a_tokens) / len(q_tokens | a_tokens)
    return round(float(jaccard), 4)


# ─── Aggregate scorer ─────────────────────────────────────────────────────────


def evaluate_rag_response(
    question: str,
    answer: str,
    retrieved_contexts: List[str],
    ground_truth: Optional[str] = None,
    embedding_fn=None,
) -> Dict[str, float]:
    """
    Compute all four RAG metrics for a single question-answer pair.

    Returns:
        {
            "faithfulness": float,
            "context_precision": float,  # requires ground_truth
            "context_recall": float,     # requires ground_truth
            "answer_relevancy": float,
            "composite": float,          # unweighted average of available scores
        }
    """
    results: Dict[str, float] = {}

    results["faithfulness"] = compute_faithfulness(answer, retrieved_contexts)
    results["answer_relevancy"] = compute_answer_relevancy(
        question, answer, embedding_fn=embedding_fn
    )

    if ground_truth:
        results["context_precision"] = compute_context_precision(
            retrieved_contexts, ground_truth
        )
        results["context_recall"] = compute_context_recall(
            retrieved_contexts, ground_truth
        )
    else:
        results["context_precision"] = None
        results["context_recall"] = None

    valid_scores = [v for v in results.values() if v is not None]
    results["composite"] = round(sum(valid_scores) / len(valid_scores), 4) if valid_scores else 0.0

    return results


# ─── Private helpers ──────────────────────────────────────────────────────────


def _split_sentences(text: str) -> List[str]:
    return re.split(r"(?<=[.!?؟])\s+", text)


def _char_ngrams(text: str, n: int) -> set:
    text = re.sub(r"\s+", " ", text)
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def _word_ngrams(text: str, n: int) -> set:
    words = text.split()
    return {" ".join(words[i : i + n]) for i in range(len(words) - n + 1)}
