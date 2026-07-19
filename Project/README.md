# Tourism AI Assistant — Production RAG System

A production-ready Retrieval-Augmented Generation (RAG) system for tourism question-answering.  
Supports Arabic and English, multiple LLM backends (OpenAI GPT-4.1 + Qwen3 local models), and  
hybrid retrieval (BM25 + dense embeddings + cross-encoder reranking).

---

## Architecture

```
User Question
     │
     ▼
BM25 Sparse Search + Dense Embedding Search
     │                        │
     └──── RRF Fusion ────────┘
                 │
          Cross-Encoder Reranking
                 │
          Context Compression
                 │
          Prompt Construction  ←── Tourism System Prompt
                 │
    OpenAI GPT-4.1 / Qwen3 Generation
                 │
             Response + Sources
```

---

## Project Structure

```
project/
├── app.py                    # Flask entry point + app factory
├── config.py                 # Central configuration (env-driven)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
│
├── api/
│   ├── routes.py             # REST endpoints
│   └── schemas.py            # Pydantic request/response models
│
├── rag/
│   ├── ingestion.py          # PDF extraction (PyMuPDF)
│   ├── chunking.py           # Recursive text chunking
│   ├── embeddings.py         # Unified embedding interface
│   ├── retrieval.py          # Hybrid BM25 + dense + reranker
│   └── generator.py          # RAG generator + model registry
│
├── models/
│   ├── openai_loader.py      # OpenAI chat models
│   └── qwen_loader.py        # Qwen3 local models (GPU/CPU)
│
├── vectorstore/
│   ├── chroma_store.py       # ChromaDB persistent store
│   └── faiss_store.py        # FAISS flat index
│
├── evaluation/
│   ├── metrics.py            # Faithfulness, Precision, Recall, Relevancy
│   └── benchmark.py          # Benchmark runner + report generator
│
├── scripts/
│   └── embedding_benchmark.py  # Embedding model comparison
│
├── tests/
│   ├── test_ingestion.py
│   ├── test_embeddings.py
│   ├── test_retrieval.py
│   └── test_api.py
│
└── data/
    └── company_knowledge.pdf   # Place your PDFs here
```

---

## Quick Start

### 1. Install dependencies

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 3. Add your PDF

```bash
cp your-tourism-guide.pdf data/
```

### 4. Start the server

```bash
python app.py
```

The API is now available at `http://localhost:5000`.

---

## Docker

### Build and run

```bash
docker compose up --build
```

### With GPU support (Qwen local models)

Uncomment the `tourism-rag-gpu` service in `docker-compose.yml` and ensure  
`nvidia-container-toolkit` is installed.

---

## API Reference

### `POST /chat`

Ask a tourism question.

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the top attractions in Cairo?"}'
```

**Response:**
```json
{
  "question": "What are the top attractions in Cairo?",
  "answer": "According to the tourism database, Cairo's top attractions include...",
  "sources": [
    {
      "source": "egypt_guide.pdf",
      "page_number": 12,
      "score": 0.94,
      "excerpt": "Cairo is home to the Pyramids of Giza..."
    }
  ],
  "model": "gpt-4.1-mini",
  "retrieved_count": 3,
  "usage": {"total_tokens": 412},
  "latency_s": 1.23
}
```

**Arabic query:**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"question": "ما هي أفضل الأماكن السياحية في القاهرة؟"}'
```

---

### `POST /upload-pdf`

Add a new PDF to the knowledge base.

```bash
curl -X POST http://localhost:5000/upload-pdf \
  -F "file=@tourism_brochure.pdf"
```

---

### `GET /health`

```bash
curl http://localhost:5000/health
```

---

### `GET /models`

List all available LLM models.

```bash
curl http://localhost:5000/models
```

---

### `POST /switch-model`

Switch the active LLM at runtime (no restart needed).

```bash
# Switch to GPT-4o
curl -X POST http://localhost:5000/switch-model \
  -d '{"model": "gpt-4o"}'

# Switch to Qwen3-8B (loads model on first use)
curl -X POST http://localhost:5000/switch-model \
  -d '{"model": "Qwen/Qwen3-8B-Instruct"}'
```

---

## Available Models

### LLM Models

| Model | Provider | Context | Notes |
|-------|----------|---------|-------|
| `gpt-4.1` | OpenAI | 1M tokens | Highest quality |
| `gpt-4o` | OpenAI | 128K tokens | Multimodal |
| `gpt-4.1-mini` | OpenAI | 1M tokens | **Default** — fast & cheap |
| `Qwen/Qwen3-4B-Instruct` | Local | 32K tokens | CPU-friendly |
| `Qwen/Qwen3-8B-Instruct` | Local | 32K tokens | Balanced |
| `Qwen/Qwen3-14B-Instruct` | Local | 32K tokens | High quality, GPU needed |

### Embedding Models

| Model | Dim | Provider | Notes |
|-------|-----|----------|-------|
| `BAAI/bge-large-en-v1.5` | 1024 | HuggingFace | **Default** — best open-source EN |
| `intfloat/e5-large-v2` | 1024 | HuggingFace | Strong EN with query prefixes |
| `intfloat/multilingual-e5-large` | 1024 | HuggingFace | Arabic + English support |
| `text-embedding-3-small` | 1536 | OpenAI | Fast, cost-efficient |
| `text-embedding-3-large` | 3072 | OpenAI | Highest OpenAI quality |

---

## Qwen Local Model Setup

```bash
# Install GPU support
pip install bitsandbytes>=0.43.3

# .env settings for 4-bit quantized Qwen3-8B on GPU
QWEN_DEVICE=cuda
QWEN_QUANTIZATION=4bit
DEFAULT_LLM_MODEL=Qwen/Qwen3-8B-Instruct
```

GPU memory requirements:
- Qwen3-4B: ~4 GB VRAM (FP16), ~2.5 GB (4-bit)
- Qwen3-8B: ~8 GB VRAM (FP16), ~5 GB (4-bit)  
- Qwen3-14B: ~14 GB VRAM (FP16), ~8 GB (4-bit)

---

## Embedding Benchmark

Compare all five embedding models on your machine:

```bash
python scripts/embedding_benchmark.py
python scripts/embedding_benchmark.py --models BAAI/bge-large-en-v1.5 intfloat/multilingual-e5-large
python scripts/embedding_benchmark.py --output reports/embedding_report.json
```

---

## RAG Evaluation

Create an evaluation dataset (`eval.json`):

```json
[
  {
    "question": "What is the best time to visit Egypt?",
    "ground_truth": "The best time to visit Egypt is October to April..."
  }
]
```

Run the benchmark:

```bash
python -m evaluation.benchmark --dataset eval.json --output reports/
```

Metrics computed:
- **Faithfulness**: Are answers grounded in retrieved context?
- **Context Precision**: Are retrieved chunks relevant?
- **Context Recall**: Is the needed information being retrieved?
- **Answer Relevancy**: Is the answer relevant to the question?

---

## Running Tests

```bash
pytest tests/ -v
pytest tests/ -v --cov=. --cov-report=html
```

---

## Configuration Reference

All settings are in `.env`. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Required for OpenAI models |
| `DEFAULT_LLM_MODEL` | `gpt-4.1-mini` | Active LLM |
| `DEFAULT_EMBEDDING_MODEL` | `BAAI/bge-large-en-v1.5` | Embedding model |
| `VECTOR_STORE_BACKEND` | `chroma` | `chroma` or `faiss` |
| `TOP_K` | `5` | Chunks to retrieve |
| `RERANK_TOP_K` | `3` | Chunks after reranking |
| `CHUNK_SIZE` | `1000` | Characters per chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `QWEN_DEVICE` | `auto` | `auto`, `cuda`, `cpu`, `mps` |
| `QWEN_QUANTIZATION` | — | `4bit` or `8bit` (GPU only) |
| `ENABLE_RERANKING` | `True` | Cross-encoder reranking |

---

## Language Support

The system automatically detects whether a query is in **Arabic** or **English**  
and responds in the same language.

- English responses: formal, clear English
- Arabic responses: الرد بالعربية الفصحى الواضحة

When no answer is found in the knowledge base:
- EN: *"I could not find this information in the tourism database."*
- AR: *"لم أتمكن من العثور على هذه المعلومات في قاعدة بيانات السياحة."*

---

## Tech Stack

- **Python 3.12** + **Flask 3.0**
- **OpenAI API** (GPT-4.1, GPT-4o, GPT-4.1-mini)
- **Qwen3** (4B / 8B / 14B local inference)
- **LangChain** (text splitting, orchestration)
- **ChromaDB** + **FAISS** (vector stores)
- **Sentence Transformers** (BGE, E5, multilingual embeddings)
- **HuggingFace Transformers** + **bitsandbytes** (Qwen quantization)
- **PyMuPDF** (PDF text extraction)
- **Docker** + **docker compose** (deployment)
