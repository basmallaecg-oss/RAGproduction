"""
Phase 3 — Embedding Model Benchmark Script.

Compares all five embedding models on:
  - Encoding speed (docs/sec)
  - Retrieval quality (MRR@5 on a synthetic query set)
  - Embedding dimension and memory footprint

Usage:
    python scripts/embedding_benchmark.py
    python scripts/embedding_benchmark.py --models BAAI/bge-large-en-v1.5 intfloat/e5-large-v2
    python scripts/embedding_benchmark.py --output reports/embedding_benchmark.json
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
)
logger = logging.getLogger(__name__)

# ─── Synthetic tourism corpus ─────────────────────────────────────────────────

SAMPLE_CORPUS = [
    "The Pyramids of Giza are one of the Seven Wonders of the Ancient World, located on the outskirts of Cairo, Egypt.",
    "The Eiffel Tower is a wrought-iron lattice tower on the Champ de Mars in Paris, France, built in 1889.",
    "The Great Wall of China stretches over 13,000 miles and was built to protect the Chinese states from invasions.",
    "Machu Picchu is a 15th-century Inca citadel located in the Eastern Cordillera of southern Peru.",
    "The Colosseum in Rome is an oval amphitheatre and could hold between 50,000 and 80,000 spectators.",
    "The Taj Mahal is an ivory-white marble mausoleum in Agra, India, built by Mughal emperor Shah Jahan.",
    "Petra, also known as the Rose City, is a historic city in southern Jordan famous for its rock-cut architecture.",
    "The Amazon Rainforest covers over 5.5 million square kilometres and spans nine countries in South America.",
    "Santorini is a Greek island in the Aegean Sea known for its white-washed buildings and blue-domed churches.",
    "The Northern Lights (Aurora Borealis) are best viewed in Iceland, Norway, Finland, and Canada.",
    "The Grand Canyon is a steep-sided canyon carved by the Colorado River in Arizona, USA.",
    "Angkor Wat is a temple complex in Cambodia, the largest religious monument in the world.",
    "The Maldives is an archipelago of 1,200 coral islands in the Indian Ocean, famous for its crystal-clear waters.",
    "Safari tourism in Kenya's Maasai Mara offers an opportunity to witness the Great Migration of wildebeest.",
    "Dubai's Burj Khalifa stands 828 metres tall and is the tallest building in the world.",
]

QUERIES_WITH_RELEVANCE = [
    {
        "query": "Which ancient wonder is located near Cairo?",
        "relevant_idx": 0,
    },
    {
        "query": "What is the tallest tower in Paris?",
        "relevant_idx": 1,
    },
    {
        "query": "Where can I see the Northern Lights?",
        "relevant_idx": 9,
    },
    {
        "query": "Tell me about the Inca ruins in Peru",
        "relevant_idx": 3,
    },
    {
        "query": "What is the largest religious structure in the world?",
        "relevant_idx": 11,
    },
    {
        "query": "Best safari destination in Africa",
        "relevant_idx": 13,
    },
    {
        "query": "World's tallest building location",
        "relevant_idx": 14,
    },
]

ALL_MODELS = [
    "text-embedding-3-small",
    "text-embedding-3-large",
    "BAAI/bge-large-en-v1.5",
    "intfloat/e5-large-v2",
    "intfloat/multilingual-e5-large",
]


# ─── Benchmark runner ─────────────────────────────────────────────────────────


def benchmark_model(model_name: str, corpus: List[str], queries_with_rel: List[Dict]) -> Dict[str, Any]:
    """Run full benchmark for a single embedding model."""
    logger.info(f"Benchmarking: {model_name}")

    try:
        from rag.embeddings import EmbeddingModel
        em = EmbeddingModel(model_name)
    except Exception as exc:
        logger.error(f"Failed to load {model_name}: {exc}")
        return {"model": model_name, "error": str(exc)}

    # ── Encoding speed ────────────────────────────────────────────────────────
    t0 = time.perf_counter()
    doc_embeddings = em.embed_documents(corpus)
    encode_time = time.perf_counter() - t0
    docs_per_sec = round(len(corpus) / encode_time, 1)

    # ── Query encoding speed ──────────────────────────────────────────────────
    queries = [q["query"] for q in queries_with_rel]
    t0 = time.perf_counter()
    query_embeddings = np.array([em.embed_query(q) for q in queries])
    query_time = (time.perf_counter() - t0) / len(queries)

    # ── Retrieval quality: MRR@5 ──────────────────────────────────────────────
    sim_matrix = cosine_similarity(query_embeddings, doc_embeddings)
    mrr_scores = []
    hits_at_1 = []
    hits_at_3 = []

    for q_idx, qr in enumerate(queries_with_rel):
        sims = sim_matrix[q_idx]
        ranked = np.argsort(sims)[::-1][:5]
        relevant = qr["relevant_idx"]

        rr = 0.0
        for rank, doc_idx in enumerate(ranked, start=1):
            if doc_idx == relevant:
                rr = 1.0 / rank
                break
        mrr_scores.append(rr)
        hits_at_1.append(1.0 if ranked[0] == relevant else 0.0)
        hits_at_3.append(1.0 if relevant in ranked[:3] else 0.0)

    mrr_at_5 = round(float(np.mean(mrr_scores)), 4)
    hit_at_1 = round(float(np.mean(hits_at_1)), 4)
    hit_at_3 = round(float(np.mean(hits_at_3)), 4)

    # ── Memory estimate ───────────────────────────────────────────────────────
    memory_mb = round(doc_embeddings.nbytes / 1024 / 1024, 3)

    result = {
        "model": model_name,
        "dimension": em.dimension,
        "provider": em.provider,
        "docs_per_sec": docs_per_sec,
        "encode_time_s": round(encode_time, 3),
        "query_time_ms": round(query_time * 1000, 2),
        "mrr_at_5": mrr_at_5,
        "hit_at_1": hit_at_1,
        "hit_at_3": hit_at_3,
        "index_memory_mb": memory_mb,
    }

    logger.info(
        f"  {model_name}: dim={em.dimension} | MRR@5={mrr_at_5:.4f} | "
        f"Hit@1={hit_at_1:.4f} | {docs_per_sec} docs/s"
    )
    return result


def run_benchmark(
    models: Optional[List[str]] = None,
    output_path: Optional[str] = None,
) -> Dict[str, Any]:
    models = models or ALL_MODELS
    results = []

    for model_name in models:
        result = benchmark_model(model_name, SAMPLE_CORPUS, QUERIES_WITH_RELEVANCE)
        results.append(result)

    report = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "corpus_size": len(SAMPLE_CORPUS),
        "num_queries": len(QUERIES_WITH_RELEVANCE),
        "models": results,
    }

    _print_leaderboard(results)

    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2))
        logger.info(f"Report saved to {out}")

    return report


def _print_leaderboard(results: List[Dict[str, Any]]) -> None:
    valid = [r for r in results if "error" not in r]
    if not valid:
        return

    sorted_results = sorted(valid, key=lambda x: x.get("mrr_at_5", 0), reverse=True)

    print("\n" + "=" * 90)
    print("  EMBEDDING MODEL BENCHMARK — LEADERBOARD")
    print("=" * 90)
    print(
        f"  {'Rank':<5} {'Model':<40} {'Dim':<6} {'MRR@5':<8} "
        f"{'Hit@1':<8} {'Hit@3':<8} {'Docs/s':<10}"
    )
    print("-" * 90)

    for rank, r in enumerate(sorted_results, 1):
        print(
            f"  {rank:<5} {r['model']:<40} {r['dimension']:<6} "
            f"{r['mrr_at_5']:<8.4f} {r['hit_at_1']:<8.4f} "
            f"{r['hit_at_3']:<8.4f} {r['docs_per_sec']:<10}"
        )
    print("=" * 90 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Embedding Model Benchmark")
    parser.add_argument(
        "--models",
        nargs="+",
        default=None,
        help="Model names to benchmark (default: all five)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Path to save JSON report (optional)",
    )
    args = parser.parse_args()

    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    run_benchmark(models=args.models, output_path=args.output)
