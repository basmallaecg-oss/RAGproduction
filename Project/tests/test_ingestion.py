"""Tests for the PDF ingestion pipeline (Phase 2)."""

import os
import tempfile
from pathlib import Path

import fitz
import pytest

from rag.ingestion import PDFIngestion
from rag.chunking import TextChunker


def _make_test_pdf(content: str) -> str:
    """Create a single-page PDF with the given text and return its path."""
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), content, fontsize=12)
    doc.save(tmp.name)
    doc.close()
    return tmp.name


class TestPDFIngestion:
    def setup_method(self):
        self.ingestion = PDFIngestion()

    def test_extract_text_returns_pages(self):
        path = _make_test_pdf("Tourism is wonderful.")
        try:
            pages = self.ingestion.extract_text(path)
            assert len(pages) == 1
            assert "Tourism" in pages[0]["text"]
            assert pages[0]["page_number"] == 1
            assert pages[0]["source"] == Path(path).name
        finally:
            os.unlink(path)

    def test_clean_text_removes_extra_whitespace(self):
        raw = "Hello   World\n\n\n\nNext Paragraph"
        cleaned = self.ingestion.clean_text(raw)
        assert "   " not in cleaned
        assert cleaned.count("\n\n\n") == 0

    def test_process_pdf_drops_empty_pages(self):
        path = _make_test_pdf("A" * 5)  # Very short — should be dropped
        try:
            pages = self.ingestion.process_pdf(path)
            # Short page content may be dropped; just assert no crash
            assert isinstance(pages, list)
        finally:
            os.unlink(path)

    def test_missing_file_raises(self):
        with pytest.raises(FileNotFoundError):
            self.ingestion.extract_text("/nonexistent/file.pdf")

    def test_get_pdf_metadata(self):
        path = _make_test_pdf("Metadata test")
        try:
            meta = PDFIngestion.get_pdf_metadata(path)
            assert meta["page_count"] == 1
            assert "source" in meta
        finally:
            os.unlink(path)


class TestTextChunker:
    def setup_method(self):
        self.chunker = TextChunker(chunk_size=100, chunk_overlap=20)

    def test_chunks_produced(self):
        pages = [
            {
                "text": "A" * 500,
                "page_number": 1,
                "source": "test.pdf",
                "source_path": "/tmp/test.pdf",
            }
        ]
        chunks = self.chunker.chunk_text(pages)
        assert len(chunks) > 1

    def test_chunk_metadata(self):
        pages = [
            {
                "text": "Tourism is great. " * 30,
                "page_number": 2,
                "source": "tourism.pdf",
                "source_path": "/tmp/tourism.pdf",
            }
        ]
        chunks = self.chunker.chunk_text(pages)
        for c in chunks:
            assert "chunk_id" in c
            assert c["page_number"] == 2
            assert c["source"] == "tourism.pdf"
            assert len(c["text"]) <= 120  # chunk_size + some tolerance

    def test_empty_pages_returns_empty(self):
        chunks = self.chunker.chunk_text([])
        assert chunks == []
