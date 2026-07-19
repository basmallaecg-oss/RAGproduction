"""
Central configuration for the Tourism AI Assistant RAG System.
All settings are driven by environment variables with sensible defaults.
"""

import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from dotenv import load_dotenv

load_dotenv()

# ─── Base Paths ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / os.getenv("DATA_DIR", "data")
VECTORSTORE_DIR = BASE_DIR / os.getenv("VECTORSTORE_DIR", "vectorstore_data")
CHROMA_DIR = VECTORSTORE_DIR / os.getenv("CHROMA_SUBDIR", "chroma_db")
FAISS_DIR = VECTORSTORE_DIR / os.getenv("FAISS_SUBDIR", "faiss_db")

for d in (DATA_DIR, CHROMA_DIR, FAISS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# ─── API Keys ─────────────────────────────────────────────────────────────────
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

# ─── Server ───────────────────────────────────────────────────────────────────
HOST: str = os.getenv("HOST", "0.0.0.0")
PORT: int = int(os.getenv("PORT", "5000"))
DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
SECRET_KEY: str = os.getenv("SECRET_KEY", "tourism-rag-secret-change-in-prod")
MAX_CONTENT_LENGTH: int = int(os.getenv("MAX_CONTENT_LENGTH", str(50 * 1024 * 1024)))  # 50 MB

# ─── Chunking ─────────────────────────────────────────────────────────────────
CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "200"))

# ─── Retrieval ────────────────────────────────────────────────────────────────
TOP_K: int = int(os.getenv("TOP_K", "5"))
RERANK_TOP_K: int = int(os.getenv("RERANK_TOP_K", "3"))
SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.3"))
MAX_CONTEXT_TOKENS: int = int(os.getenv("MAX_CONTEXT_TOKENS", "3000"))
BM25_WEIGHT: float = float(os.getenv("BM25_WEIGHT", "0.3"))
DENSE_WEIGHT: float = float(os.getenv("DENSE_WEIGHT", "0.7"))

# ─── Embedding Models Registry ────────────────────────────────────────────────
EMBEDDING_MODELS: Dict[str, Dict[str, Any]] = {
    "text-embedding-3-small": {
        "provider": "openai",
        "dimension": 1536,
        "description": "OpenAI text-embedding-3-small — fast & cost-efficient",
        "max_batch": 2048,
    },
    "text-embedding-3-large": {
        "provider": "openai",
        "dimension": 3072,
        "description": "OpenAI text-embedding-3-large — highest quality OpenAI embedding",
        "max_batch": 2048,
    },
    "BAAI/bge-large-en-v1.5": {
        "provider": "huggingface",
        "dimension": 1024,
        "description": "BGE-Large-EN — top-tier open-source English embedding",
        "max_batch": 256,
        "prefix": {"query": "", "passage": ""},
    },
    "intfloat/e5-large-v2": {
        "provider": "huggingface",
        "dimension": 1024,
        "description": "E5-Large-v2 — strong English embedding with query/passage prefixes",
        "max_batch": 256,
        "prefix": {"query": "query: ", "passage": "passage: "},
    },
    "intfloat/multilingual-e5-large": {
        "provider": "huggingface",
        "dimension": 1024,
        "description": "Multilingual-E5-Large — supports Arabic + English + 100 languages",
        "max_batch": 256,
        "prefix": {"query": "query: ", "passage": "passage: "},
    },
}

DEFAULT_EMBEDDING_MODEL: str = os.getenv(
    "DEFAULT_EMBEDDING_MODEL", "BAAI/bge-large-en-v1.5"
)

# ─── LLM Models Registry ──────────────────────────────────────────────────────
LLM_MODELS: Dict[str, Dict[str, Any]] = {
    "gpt-4.1": {
        "provider": "openai",
        "description": "GPT-4.1 — Anthropic's most capable GPT-4 variant",
        "max_tokens": 8192,
        "context_window": 1047576,
    },
    "gpt-4o": {
        "provider": "openai",
        "description": "GPT-4o — Multimodal, fast, high-intelligence OpenAI model",
        "max_tokens": 4096,
        "context_window": 128000,
    },
    "gpt-4.1-mini": {
        "provider": "openai",
        "description": "GPT-4.1-mini — Fast, cost-efficient for production RAG",
        "max_tokens": 4096,
        "context_window": 1047576,
    },
    "Qwen/Qwen3-4B-Instruct": {
        "provider": "qwen",
        "description": "Qwen3-4B — Lightweight, fast local inference",
        "max_tokens": 2048,
        "context_window": 32768,
    },
    "Qwen/Qwen3-8B-Instruct": {
        "provider": "qwen",
        "description": "Qwen3-8B — Balanced performance/speed for local inference",
        "max_tokens": 2048,
        "context_window": 32768,
    },
    "Qwen/Qwen3-14B-Instruct": {
        "provider": "qwen",
        "description": "Qwen3-14B — High-quality local inference, GPU recommended",
        "max_tokens": 2048,
        "context_window": 32768,
    },
}

DEFAULT_LLM_MODEL: str = os.getenv("DEFAULT_LLM_MODEL", "gpt-4.1-mini")

# ─── Qwen / Local Model Settings ──────────────────────────────────────────────
QWEN_DEVICE: str = os.getenv("QWEN_DEVICE", "auto")          # auto | cuda | cpu | mps
QWEN_QUANTIZATION: Optional[str] = os.getenv("QWEN_QUANTIZATION")  # 4bit | 8bit | None
QWEN_MAX_NEW_TOKENS: int = int(os.getenv("QWEN_MAX_NEW_TOKENS", "2048"))
QWEN_TEMPERATURE: float = float(os.getenv("QWEN_TEMPERATURE", "0.7"))
QWEN_ENABLE_THINKING: bool = os.getenv("QWEN_ENABLE_THINKING", "False").lower() == "true"

# ─── Reranker ─────────────────────────────────────────────────────────────────
RERANKER_MODEL: str = os.getenv(
    "RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"
)
ENABLE_RERANKING: bool = os.getenv("ENABLE_RERANKING", "True").lower() == "true"

# ─── Vector Store ─────────────────────────────────────────────────────────────
CHROMA_COLLECTION_NAME: str = os.getenv("CHROMA_COLLECTION_NAME", "tourism_knowledge")
VECTOR_STORE_BACKEND: str = os.getenv("VECTOR_STORE_BACKEND", "chroma")  # chroma | faiss

# ─── Logging ──────────────────────────────────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# ─── Tourism System Prompt ────────────────────────────────────────────────────
TOURISM_SYSTEM_PROMPT = """\
You are a professional Tourism AI Assistant with deep expertise in travel \
destinations, hotels, activities, cultural experiences, and travel planning.

STRICT OPERATING RULES:
1. Answer ONLY using information present in the CONTEXT section below.
2. NEVER hallucinate, invent, or extrapolate facts not found in the context.
3. If the requested information is absent from the context, respond exactly:
   - English: "I could not find this information in the tourism database."
   - Arabic:  "لم أتمكن من العثور على هذه المعلومات في قاعدة بيانات السياحة."
4. Detect the language of the user's question and reply in that same language.
5. Be concise, accurate, helpful, and professional.
6. When citing information, mention the source document if available.
7. Prioritise traveller safety, authenticity, and practical guidance.

LANGUAGE SUPPORT:
- English: Respond in clear, formal English.
- Arabic (العربية): الرد بالعربية الفصحى الواضحة والمختصرة.

CONTEXT:
{context}

QUESTION: {question}

ANSWER:\
"""

OPENAI_GENERATION_TEMPERATURE: float = float(
    os.getenv("OPENAI_GENERATION_TEMPERATURE", "0.3")
)
OPENAI_MAX_TOKENS: int = int(os.getenv("OPENAI_MAX_TOKENS", "1024"))
