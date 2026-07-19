"""
Tourism AI Assistant — Flask Application Entry Point.

Bootstraps all RAG components (embedding model, vector store, retriever,
generator) and attaches them to the Flask app context so that route handlers
can access them via current_app.
"""

import logging
import os
from pathlib import Path

from flask import Flask
from flask_cors import CORS

import config
from api.routes import bp as api_bp
from rag.ingestion import PDFIngestion
from rag.chunking import TextChunker
from rag.embeddings import get_embedding_model
from rag.retrieval import HybridRetriever
from rag.generator import RAGGenerator, registry

logger = logging.getLogger(__name__)


def create_app() -> Flask:
    """Application factory — creates and configures the Flask app."""
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

    CORS(app)

    # ── Vector store ──────────────────────────────────────────────────────────
    if config.VECTOR_STORE_BACKEND == "faiss":
        from vectorstore.faiss_store import FAISSStore
        embedding_model = get_embedding_model(config.DEFAULT_EMBEDDING_MODEL)
        vector_store = FAISSStore(dimension=embedding_model.dimension)
        logger.info("Using FAISS vector store")
    else:
        from vectorstore.chroma_store import ChromaStore
        embedding_model = get_embedding_model(config.DEFAULT_EMBEDDING_MODEL)
        vector_store = ChromaStore()
        logger.info("Using ChromaDB vector store")

    # ── Retriever ─────────────────────────────────────────────────────────────
    retriever = HybridRetriever(
        vector_store=vector_store,
        embedding_model=embedding_model,
    )

    # ── Generator / model registry ────────────────────────────────────────────
    rag_generator = RAGGenerator(model_registry=registry)

    # ── Ingestion utilities ───────────────────────────────────────────────────
    ingestion = PDFIngestion()
    chunker = TextChunker()

    # ── Attach to app context ─────────────────────────────────────────────────
    app.vector_store = vector_store
    app.retriever = retriever
    app.rag_generator = rag_generator
    app.registry = registry
    app.embedding_model = embedding_model
    app.ingestion = ingestion
    app.chunker = chunker

    # ── Seed knowledge base from data/ directory on startup ───────────────────
    _seed_knowledge_base(app, ingestion, chunker, embedding_model, vector_store, retriever)

    # ── Register blueprints ───────────────────────────────────────────────────
    app.register_blueprint(api_bp)

    logger.info(
        f"Tourism AI Assistant ready | "
        f"model={config.DEFAULT_LLM_MODEL} | "
        f"embedding={config.DEFAULT_EMBEDDING_MODEL} | "
        f"store={config.VECTOR_STORE_BACKEND}"
    )
    return app


def _seed_knowledge_base(app, ingestion, chunker, embedding_model, vector_store, retriever):
    """
    On startup, ingest any PDFs found in the data/ directory that are not
    already in the vector store.  This makes the app immediately usable
    without manual uploads.
    """
    if vector_store.count() > 0:
        logger.info(
            f"Vector store already has {vector_store.count()} chunks — skipping seed."
        )
        return

    pdf_files = list(config.DATA_DIR.glob("*.pdf"))
    if not pdf_files:
        logger.info(
            "No PDFs found in data/ — upload one via POST /upload-pdf to get started."
        )
        return

    all_chunks = []
    for pdf_path in pdf_files:
        try:
            logger.info(f"Seeding knowledge base from: {pdf_path.name}")
            pages = ingestion.process_pdf(str(pdf_path))
            chunks = chunker.chunk_text(pages)
            texts = [c["text"] for c in chunks]
            embeddings = embedding_model.embed_documents(texts)
            vector_store.add_documents(chunks, embeddings)
            all_chunks.extend(chunks)
            logger.info(f"Seeded {len(chunks)} chunks from {pdf_path.name}")
        except Exception as exc:
            logger.error(f"Failed to seed {pdf_path.name}: {exc}")

    if all_chunks and hasattr(retriever, "_build_bm25"):
        retriever._corpus_chunks = all_chunks
        retriever._build_bm25(all_chunks)


# ─── Entry point ──────────────────────────────────────────────────────────────

flask_app = create_app()

if __name__ == "__main__":
    flask_app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
        use_reloader=False,  # Disable reloader to avoid double-loading heavy models
    )
