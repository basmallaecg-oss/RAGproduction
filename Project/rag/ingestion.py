"""
Phase 2 — PDF Ingestion Pipeline.

Extracts text from PDF files using PyMuPDF, cleans it, and returns
structured page records ready for chunking.
"""

import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PDFIngestion:
    """Handles PDF loading, text extraction, and basic cleaning."""

    # Characters to strip: keep printable ASCII + Arabic Unicode block
    _CLEAN_PATTERN = re.compile(r"[^\x09\x0A\x0D\x20-\x7E؀-ۿݐ-ݿ]")
    _MULTI_NEWLINE = re.compile(r"\n{3,}")
    _MULTI_SPACE = re.compile(r"[ \t]{2,}")
    _HYPHEN_BREAK = re.compile(r"-\n(\w)")  # re-join hyphenated line-breaks

    def extract_text(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extract raw text from every page of a PDF.

        Returns a list of page dicts:
          {page_number, text, source, width, height}
        """
        path = Path(pdf_path)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        logger.info(f"Extracting text from: {path.name}")
        pages: List[Dict[str, Any]] = []

        doc = fitz.open(str(path))
        try:
            for idx, page in enumerate(doc):
                raw = page.get_text("text")  # plain text extraction
                rect = page.rect
                pages.append(
                    {
                        "page_number": idx + 1,
                        "text": raw,
                        "source": path.name,
                        "source_path": str(path),
                        "width": rect.width,
                        "height": rect.height,
                    }
                )
        finally:
            doc.close()

        logger.info(f"Extracted {len(pages)} pages from {path.name}")
        return pages

    def clean_text(self, text: str) -> str:
        """
        Normalise extracted PDF text:
        - Re-join hyphenated line-breaks
        - Collapse excessive blank lines / spaces
        - Strip non-printable / non-Arabic characters
        """
        text = self._HYPHEN_BREAK.sub(r"\1", text)
        text = self._CLEAN_PATTERN.sub("", text)
        text = self._MULTI_SPACE.sub(" ", text)
        text = self._MULTI_NEWLINE.sub("\n\n", text)
        return text.strip()

    def process_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Full ingestion pipeline: extract → clean.

        Returns cleaned page records (pages with no usable text are dropped).
        """
        pages = self.extract_text(pdf_path)
        processed: List[Dict[str, Any]] = []

        for page in pages:
            cleaned = self.clean_text(page["text"])
            if len(cleaned) < 20:  # skip near-empty pages
                logger.debug(
                    f"Skipping page {page['page_number']} (too short after cleaning)"
                )
                continue
            page["text"] = cleaned
            processed.append(page)

        logger.info(
            f"Processed {len(processed)}/{len(pages)} non-empty pages "
            f"from {Path(pdf_path).name}"
        )
        return processed

    def process_multiple(self, pdf_paths: List[str]) -> List[Dict[str, Any]]:
        """Ingest multiple PDFs and merge page records."""
        all_pages: List[Dict[str, Any]] = []
        for path in pdf_paths:
            try:
                all_pages.extend(self.process_pdf(path))
            except Exception as exc:
                logger.error(f"Failed to ingest {path}: {exc}")
        return all_pages

    @staticmethod
    def get_pdf_metadata(pdf_path: str) -> Dict[str, Any]:
        """Return document-level metadata (title, author, pages, …)."""
        doc = fitz.open(pdf_path)
        meta = doc.metadata or {}
        page_count = len(doc)
        doc.close()
        return {
            "title": meta.get("title", ""),
            "author": meta.get("author", ""),
            "subject": meta.get("subject", ""),
            "page_count": page_count,
            "source": Path(pdf_path).name,
        }
