"""Integration tests for Flask API endpoints (Phase 6)."""

import json
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def app():
    """Create a Flask test app with all heavy components mocked."""
    # Mock heavy components before importing app
    mock_em = MagicMock()
    mock_em.model_name = "BAAI/bge-large-en-v1.5"
    mock_em.dimension = 1024
    mock_em.embed_documents.return_value = __import__("numpy").zeros((1, 1024))
    mock_em.embed_query.return_value = __import__("numpy").zeros(1024)

    mock_store = MagicMock()
    mock_store.count.return_value = 5
    mock_store.query.return_value = [
        {
            "chunk_id": "c1",
            "text": "The Pyramids of Giza are located in Cairo, Egypt.",
            "score": 0.92,
            "source": "egypt.pdf",
            "page_number": 1,
            "chunk_index": 0,
        }
    ]
    mock_store.list_sources.return_value = ["egypt.pdf"]

    mock_retriever = MagicMock()
    mock_retriever.retrieve_documents.return_value = [
        {
            "chunk_id": "c1",
            "text": "The Pyramids of Giza are located in Cairo, Egypt.",
            "score": 0.92,
            "rerank_score": 0.95,
            "source": "egypt.pdf",
            "page_number": 1,
            "chunk_index": 0,
        }
    ]

    mock_gen = MagicMock()
    mock_gen.generate_answer.return_value = {
        "question": "Where are the Pyramids?",
        "answer": "The Pyramids of Giza are located in Cairo, Egypt.",
        "sources": [
            {
                "source": "egypt.pdf",
                "page_number": 1,
                "score": 0.95,
                "excerpt": "The Pyramids of Giza are located in Cairo, Egypt.",
            }
        ],
        "model": "gpt-4.1-mini",
        "usage": {"total_tokens": 150},
        "retrieved_count": 1,
    }
    mock_gen.answer_without_context.return_value = {
        "question": "Unknown?",
        "answer": "I could not find this information in the tourism database.",
        "sources": [],
        "model": "gpt-4.1-mini",
        "usage": {},
        "retrieved_count": 0,
    }

    mock_registry = MagicMock()
    mock_registry.current_model_name = "gpt-4.1-mini"
    mock_registry.list_models.return_value = [
        {
            "name": "gpt-4.1-mini",
            "provider": "openai",
            "description": "Fast model",
            "loaded": True,
            "active": True,
            "max_tokens": 4096,
            "context_window": 1047576,
        }
    ]
    mock_registry.switch_model.return_value = {
        "previous_model": "gpt-4.1-mini",
        "current_model": "gpt-4o",
    }

    with patch("app.get_embedding_model", return_value=mock_em), \
         patch("app.HybridRetriever", return_value=mock_retriever), \
         patch("app.RAGGenerator", return_value=mock_gen), \
         patch("app.registry", mock_registry):

        from app import create_app as _create_app

        flask_app = _create_app()
        flask_app.config["TESTING"] = True

        # Patch all app attributes directly
        flask_app.vector_store = mock_store
        flask_app.retriever = mock_retriever
        flask_app.rag_generator = mock_gen
        flask_app.registry = mock_registry
        flask_app.embedding_model = mock_em
        flask_app.ingestion = MagicMock()
        flask_app.chunker = MagicMock()

    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


# ─── /health ──────────────────────────────────────────────────────────────────


def test_health_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert "active_model" in data
    assert "document_count" in data


# ─── /models ──────────────────────────────────────────────────────────────────


def test_list_models(client):
    resp = client.get("/models")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "active_model" in data
    assert isinstance(data["models"], list)


# ─── /chat ────────────────────────────────────────────────────────────────────


def test_chat_valid_question(client):
    resp = client.post(
        "/chat",
        data=json.dumps({"question": "Where are the Pyramids?"}),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert "answer" in data
    assert "sources" in data
    assert "question" in data


def test_chat_missing_question(client):
    resp = client.post(
        "/chat",
        data=json.dumps({}),
        content_type="application/json",
    )
    assert resp.status_code == 422


def test_chat_empty_question(client):
    resp = client.post(
        "/chat",
        data=json.dumps({"question": ""}),
        content_type="application/json",
    )
    assert resp.status_code == 422


# ─── /switch-model ────────────────────────────────────────────────────────────


def test_switch_model_valid(client):
    resp = client.post(
        "/switch-model",
        data=json.dumps({"model": "gpt-4o"}),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert "current_model" in data


def test_switch_model_invalid(client):
    resp = client.post(
        "/switch-model",
        data=json.dumps({"model": "nonexistent-model-xyz"}),
        content_type="application/json",
    )
    assert resp.status_code == 422


# ─── /sources ─────────────────────────────────────────────────────────────────


def test_list_sources(client):
    resp = client.get("/sources")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "sources" in data
    assert isinstance(data["sources"], list)
