"""
Phase 2 — Text Chunking.

Splits cleaned page text into overlapping chunks using LangChain's
RecursiveCharacterTextSplitter (1000 chars / 200 overlap by default).
Each chunk carries full source metadata for citation.
"""

import logging
import hashlib
from typing import List, Dict, Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

import config

logger = logging.getLogger(__name__)


class TextChunker:
    """
    Splits page-level text records into smaller, overlapping chunks
    suitable for embedding and retrieval.
    """

    def __init__(
        self,
        chunk_size: int = config.CHUNK_SIZE,
        chunk_overlap: int = config.CHUNK_OVERLAP,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""],
            length_function=len,
            is_separator_regex=False,
        )
        logger.debug(
            f"TextChunker initialised — size={chunk_size}, overlap={chunk_overlap}"
        )

    def chunk_text(self, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Chunk a list of page dicts into smaller text segments.

        Each returned chunk dict contains:
          text, chunk_id, chunk_index, page_number, source, source_path,
          char_start, char_end
        """
        chunks: List[Dict[str, Any]] = []
        global_idx = 0

        for page in pages:
            raw_text = page["text"]
            if not raw_text:
                continue

            page_chunks = self._splitter.split_text(raw_text)

            char_cursor = 0
            for local_idx, chunk_text in enumerate(page_chunks):
                char_start = raw_text.find(chunk_text, char_cursor)
                if char_start == -1:
                    char_start = char_cursor
                char_end = char_start + len(chunk_text)
                char_cursor = max(char_start, char_end - self.chunk_overlap)

                chunk_id = _make_chunk_id(
                    page.get("source", "unknown"),
                    page.get("page_number", 0),
                    local_idx,
                )

                chunks.append(
                    {
                        "text": chunk_text,
                        "chunk_id": chunk_id,
                        "chunk_index": global_idx,
                        "local_chunk_index": local_idx,
                        "page_number": page.get("page_number", 0),
                        "source": page.get("source", "unknown"),
                        "source_path": page.get("source_path", ""),
                        "char_start": char_start,
                        "char_end": char_end,
                    }
                )
                global_idx += 1

        logger.info(
            f"Produced {len(chunks)} chunks from {len(pages)} pages "
            f"(avg {len(chunks) // max(len(pages), 1)} chunks/page)"
        )
        return chunks

    def chunk_raw_text(
        self, text: str, source: str = "raw", page_number: int = 1
    ) -> List[Dict[str, Any]]:
        """Convenience wrapper for chunking a raw string directly."""
        return self.chunk_text(
            [{"text": text, "source": source, "page_number": page_number, "source_path": ""}]
        )


def _make_chunk_id(source: str, page_num: int, local_idx: int) -> str:
    """Deterministic, URL-safe chunk identifier."""
    raw = f"{source}::p{page_num}::c{local_idx}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]
