"""Tests for the embedding layer (Phase 3)."""

import numpy as np
import pytest


class TestEmbeddingModelHuggingFace:
    """Tests for the BGE-Large HuggingFace embedding model."""

    @pytest.fixture(scope="class")
    def model(self):
        from rag.embeddings import EmbeddingModel
        return EmbeddingModel("BAAI/bge-large-en-v1.5")

    def test_embed_documents_shape(self, model):
        texts = ["Hello world", "Tourism in Egypt"]
        vecs = model.embed_documents(texts)
        assert vecs.shape == (2, model.dimension)
        assert vecs.dtype == np.float32

    def test_embed_query_shape(self, model):
        vec = model.embed_query("Where is the Eiffel Tower?")
        assert vec.shape == (model.dimension,)

    def test_embeddings_normalized(self, model):
        vecs = model.embed_documents(["Test sentence"])
        norms = np.linalg.norm(vecs, axis=1)
        np.testing.assert_allclose(norms, 1.0, atol=1e-5)

    def test_empty_input(self, model):
        vecs = model.embed_documents([])
        assert vecs.shape == (0, model.dimension)

    def test_similar_texts_closer(self, model):
        similar = ["The Pyramids of Giza in Cairo", "Giza Pyramids are in Egypt"]
        different = ["Python programming language", "Machine learning algorithms"]
        vecs_sim = model.embed_documents(similar)
        vecs_diff = model.embed_documents(different)
        sim_score = float(np.dot(vecs_sim[0], vecs_sim[1]))
        diff_score = float(np.dot(vecs_sim[0], vecs_diff[0]))
        assert sim_score > diff_score


class TestEmbeddingModelCaching:
    def test_singleton_cache(self):
        from rag.embeddings import get_embedding_model
        m1 = get_embedding_model("BAAI/bge-large-en-v1.5")
        m2 = get_embedding_model("BAAI/bge-large-en-v1.5")
        assert m1 is m2

    def test_unknown_model_raises(self):
        from rag.embeddings import EmbeddingModel
        with pytest.raises(ValueError):
            EmbeddingModel("nonexistent/model-xyz")
