"""
Phase 9 — RAG Benchmark Runner.

Runs a test dataset through the full RAG pipeline, computes all four
evaluation metrics per sample, and saves a CSV + JSON report.

Usage:
    python -m evaluation.benchmark --dataset eval_dataset.json --output reports/

Dataset JSON format (list of records):
    [
      {
        "question": "What are the top attractions in Cairo?",
        "ground_truth": "The Pyramids of Giza, the Egyptian Museum, and Khan el-Khalili..."
      },
      ...
    ]
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

import pandas as pd

from evaluation.metrics import evaluate_rag_response

logger = logging.getLogger(__name__)


class RAGBenchmark:
    """
    Orchestrates benchmark evaluation of the RAG pipeline.

    Requires the Flask app to be running OR the RAG pipeline objects
    to be passed directly.
    """

    def __init__(
        self,
        retriever=None,
        rag_generator=None,
        embedding_fn=None,
    ):
        self.retriever = retriever
        self.rag_generator = rag_generator
        self.embedding_fn = embedding_fn

    def run(
        self,
        dataset: List[Dict[str, str]],
        top_k: int = 5,
        rerank_top_k: int = 3,
    ) -> Dict[str, Any]:
        """
        Evaluate the RAG pipeline on a list of {question, ground_truth} records.

        Returns a full report dict with per-sample and aggregate metrics.
        """
        results: List[Dict[str, Any]] = []
        start_time = time.perf_counter()

        for i, sample in enumerate(dataset, 1):
            question = sample.get("question", "")
            ground_truth = sample.get("ground_truth")

            logger.info(f"[{i}/{len(dataset)}] Evaluating: {question[:60]}…")
            sample_result = self._evaluate_sample(
                question, ground_truth, top_k, rerank_top_k
            )
            results.append(sample_result)

        elapsed = round(time.perf_counter() - start_time, 2)
        report = self._aggregate_report(results, elapsed)

        logger.info(
            f"Benchmark complete — {len(results)} samples in {elapsed}s | "
            f"composite={report['aggregate']['composite']:.4f}"
        )
        return report

    def _evaluate_sample(
        self,
        question: str,
        ground_truth: Optional[str],
        top_k: int,
        rerank_top_k: int,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()

        try:
            docs = self.retriever.retrieve_documents(
                query=question, top_k=top_k, rerank_top_k=rerank_top_k
            )
            if docs:
                gen_result = self.rag_generator.generate_answer(
                    question=question, documents=docs
                )
            else:
                gen_result = self.rag_generator.answer_without_context(question)

            answer = gen_result["answer"]
            retrieved_texts = [d["text"] for d in docs]
            model = gen_result.get("model", "unknown")

            metrics = evaluate_rag_response(
                question=question,
                answer=answer,
                retrieved_contexts=retrieved_texts,
                ground_truth=ground_truth,
                embedding_fn=self.embedding_fn,
            )

        except Exception as exc:
            logger.error(f"Sample evaluation error: {exc}")
            answer = ""
            retrieved_texts = []
            model = "error"
            metrics = {
                "faithfulness": 0.0,
                "context_precision": None,
                "context_recall": None,
                "answer_relevancy": 0.0,
                "composite": 0.0,
            }

        return {
            "question": question,
            "ground_truth": ground_truth,
            "answer": answer,
            "model": model,
            "retrieved_count": len(retrieved_texts),
            "latency_s": round(time.perf_counter() - t0, 3),
            **metrics,
        }

    @staticmethod
    def _aggregate_report(
        results: List[Dict[str, Any]], elapsed: float
    ) -> Dict[str, Any]:
        df = pd.DataFrame(results)

        numeric_cols = [
            "faithfulness",
            "context_precision",
            "context_recall",
            "answer_relevancy",
            "composite",
        ]

        agg: Dict[str, Any] = {}
        for col in numeric_cols:
            if col in df.columns:
                valid = df[col].dropna()
                agg[col] = round(float(valid.mean()), 4) if len(valid) > 0 else None

        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "total_samples": len(results),
            "total_elapsed_s": elapsed,
            "avg_latency_s": round(df["latency_s"].mean(), 3),
            "aggregate": agg,
            "samples": results,
        }


# ─── Report writers ───────────────────────────────────────────────────────────


def save_report(report: Dict[str, Any], output_dir: str = "reports") -> Dict[str, str]:
    """Save report as both JSON and CSV in output_dir."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    json_path = out / f"rag_benchmark_{ts}.json"
    csv_path = out / f"rag_benchmark_{ts}.csv"

    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False))

    samples_df = pd.DataFrame(report["samples"])
    samples_df.to_csv(csv_path, index=False)

    logger.info(f"Report saved → {json_path}")
    logger.info(f"CSV saved    → {csv_path}")

    return {"json": str(json_path), "csv": str(csv_path)}


def print_summary(report: Dict[str, Any]) -> None:
    """Pretty-print the aggregate metrics table."""
    agg = report["aggregate"]
    print("\n" + "=" * 50)
    print("  RAG EVALUATION REPORT")
    print("=" * 50)
    print(f"  Samples   : {report['total_samples']}")
    print(f"  Elapsed   : {report['total_elapsed_s']}s")
    print(f"  Avg Latency: {report['avg_latency_s']}s/sample")
    print("-" * 50)
    for metric, value in agg.items():
        label = metric.replace("_", " ").title()
        val_str = f"{value:.4f}" if value is not None else "N/A (no ground truth)"
        print(f"  {label:<22}: {val_str}")
    print("=" * 50 + "\n")


# ─── CLI entrypoint ───────────────────────────────────────────────────────────


def _cli():
    parser = argparse.ArgumentParser(description="RAG Benchmark Runner")
    parser.add_argument("--dataset", required=True, help="Path to JSON dataset file")
    parser.add_argument("--output", default="reports", help="Output directory for reports")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--rerank-top-k", type=int, default=3)
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {args.dataset}")

    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)

    # Bootstrap the app
    from app import create_app
    flask_app = create_app()
    with flask_app.app_context():
        benchmark = RAGBenchmark(
            retriever=flask_app.retriever,
            rag_generator=flask_app.rag_generator,
            embedding_fn=flask_app.embedding_model.embed_documents,
        )
        report = benchmark.run(
            dataset, top_k=args.top_k, rerank_top_k=args.rerank_top_k
        )

    paths = save_report(report, args.output)
    print_summary(report)
    print(f"Reports written to:\n  JSON: {paths['json']}\n  CSV:  {paths['csv']}")


if __name__ == "__main__":
    _cli()
