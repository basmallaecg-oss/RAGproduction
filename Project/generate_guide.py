"""
Tourism RAG System — Complete Educational Guide Generator
Run: python generate_guide.py
Output: Tourism_RAG_Educational_Guide.pdf
"""

import subprocess, sys

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg, "-q"])

try:
    from reportlab.lib.pagesizes import A4
except ImportError:
    install("reportlab")

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import Preformatted

# ── Output path ──────────────────────────────────────────────────────────────
OUTPUT = "Tourism_RAG_Educational_Guide.pdf"

# ── Colour palette ───────────────────────────────────────────────────────────
C_BLUE   = colors.HexColor("#1A3A5C")
C_ACCENT = colors.HexColor("#2980B9")
C_GREEN  = colors.HexColor("#27AE60")
C_ORANGE = colors.HexColor("#E67E22")
C_LIGHT  = colors.HexColor("#EBF5FB")
C_CODE   = colors.HexColor("#1E1E2E")
C_CODEBG = colors.HexColor("#F4F4F8")
C_GRAY   = colors.HexColor("#7F8C8D")
C_RED    = colors.HexColor("#C0392B")

# ── Styles ───────────────────────────────────────────────────────────────────
styles = getSampleStyleSheet()

def S(name, **kw):
    """Create a named ParagraphStyle."""
    return ParagraphStyle(name, **kw)

TITLE_STYLE = S("BookTitle",
    fontSize=32, leading=40, textColor=C_BLUE,
    alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=12)

SUBTITLE_STYLE = S("BookSubtitle",
    fontSize=16, leading=22, textColor=C_ACCENT,
    alignment=TA_CENTER, fontName="Helvetica", spaceAfter=6)

CH_STYLE = S("ChapterTitle",
    fontSize=22, leading=28, textColor=C_BLUE,
    fontName="Helvetica-Bold", spaceBefore=18, spaceAfter=10,
    borderPad=4)

H2_STYLE = S("H2",
    fontSize=15, leading=20, textColor=C_ACCENT,
    fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6)

H3_STYLE = S("H3",
    fontSize=12, leading=16, textColor=C_BLUE,
    fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4)

H4_STYLE = S("H4",
    fontSize=11, leading=14, textColor=C_GREEN,
    fontName="Helvetica-Bold", spaceBefore=8, spaceAfter=3)

BODY_STYLE = S("Body",
    fontSize=10.5, leading=16, textColor=colors.black,
    fontName="Helvetica", spaceBefore=4, spaceAfter=6,
    alignment=TA_JUSTIFY)

BULLET_STYLE = S("Bullet",
    fontSize=10.5, leading=15, textColor=colors.black,
    fontName="Helvetica", leftIndent=20, spaceBefore=2, spaceAfter=2,
    bulletIndent=8)

CODE_STYLE = S("Code",
    fontSize=8.5, leading=12, textColor=colors.black,
    fontName="Courier", backColor=C_CODEBG,
    leftIndent=10, rightIndent=10,
    spaceBefore=6, spaceAfter=6,
    borderWidth=1, borderColor=colors.HexColor("#CCCCCC"),
    borderPad=6)

NOTE_STYLE = S("Note",
    fontSize=10, leading=14, textColor=colors.HexColor("#2C3E50"),
    fontName="Helvetica-Oblique", leftIndent=16,
    borderWidth=2, borderColor=C_ACCENT, borderPad=6,
    backColor=C_LIGHT, spaceBefore=6, spaceAfter=6)

CAPTION_STYLE = S("Caption",
    fontSize=9, leading=12, textColor=C_GRAY,
    fontName="Helvetica-Oblique", alignment=TA_CENTER,
    spaceBefore=2, spaceAfter=8)

TOC_STYLE = S("TOC",
    fontSize=11, leading=18, textColor=C_BLUE,
    fontName="Helvetica", leftIndent=0, spaceBefore=2)

TOC2_STYLE = S("TOC2",
    fontSize=10, leading=16, textColor=colors.black,
    fontName="Helvetica", leftIndent=20, spaceBefore=1)

# ── Helpers ───────────────────────────────────────────────────────────────────

def ch(title):
    return [Paragraph(title, CH_STYLE), HRFlowable(width="100%", thickness=2, color=C_ACCENT, spaceAfter=10)]

def h2(t): return Paragraph(t, H2_STYLE)
def h3(t): return Paragraph(t, H3_STYLE)
def h4(t): return Paragraph(t, H4_STYLE)
def p(t):  return Paragraph(t, BODY_STYLE)
def b(t):  return Paragraph(f"• {t}", BULLET_STYLE)
def note(t): return Paragraph(f"<b>📌 Note:</b> {t}", NOTE_STYLE)
def sp(n=1): return Spacer(1, n * 0.3 * cm)

def code(text):
    return Preformatted(text, CODE_STYLE)

def caption(t): return Paragraph(t, CAPTION_STYLE)

def diagram(rows, col_widths=None, header_row=True):
    """Build an ASCII-style table diagram."""
    if not col_widths:
        col_widths = [A4[0] - 4*cm] * 1
    t = Table(rows, colWidths=col_widths, repeatRows=1 if header_row else 0)
    style = [
        ('BACKGROUND', (0,0), (-1,0), C_BLUE),
        ('TEXTCOLOR',  (0,0), (-1,0), colors.white),
        ('FONTNAME',   (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0,0), (-1,0), 10),
        ('ALIGN',      (0,0), (-1,-1), 'CENTER'),
        ('VALIGN',     (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, C_LIGHT]),
        ('FONTNAME',   (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE',   (0,1), (-1,-1), 9),
        ('GRID',       (0,0), (-1,-1), 0.5, colors.HexColor("#BDC3C7")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]
    t.setStyle(TableStyle(style))
    return t

def flow_diagram(steps, title=""):
    """Render a vertical flow diagram as a table."""
    rows = []
    if title:
        rows.append([Paragraph(f"<b>{title}</b>", S("FT", fontSize=10,
            fontName="Helvetica-Bold", textColor=colors.white, alignment=TA_CENTER))])
    for i, step in enumerate(steps):
        rows.append([Paragraph(step, S(f"FS{i}", fontSize=10,
            fontName="Helvetica", textColor=colors.black, alignment=TA_CENTER))])
        if i < len(steps)-1:
            rows.append([Paragraph("▼", S(f"FA{i}", fontSize=14,
                fontName="Helvetica", textColor=C_ACCENT, alignment=TA_CENTER))])
    w = A4[0] - 6*cm
    t = Table([[r[0]] for r in rows], colWidths=[w])
    ts = []
    row_i = 0
    if title:
        ts += [('BACKGROUND', (0,0),(0,0), C_BLUE),
               ('TOPPADDING',(0,0),(0,0),8),('BOTTOMPADDING',(0,0),(0,0),8)]
        row_i = 1
    for i, step in enumerate(steps):
        ri = row_i + i*2
        bg = C_LIGHT if i % 2 == 0 else colors.white
        ts += [('BACKGROUND',(0,ri),(0,ri), bg),
               ('GRID',(0,ri),(0,ri),1, C_ACCENT),
               ('TOPPADDING',(0,ri),(0,ri),8),
               ('BOTTOMPADDING',(0,ri),(0,ri),8)]
        if i < len(steps)-1:
            ts += [('BACKGROUND',(0,ri+1),(0,ri+1),colors.white),
                   ('TOPPADDING',(0,ri+1),(0,ri+1),2),
                   ('BOTTOMPADDING',(0,ri+1),(0,ri+1),2)]
    t.setStyle(TableStyle(ts))
    return t

# ═══════════════════════════════════════════════════════════════════════════════
# CONTENT BUILDER
# ═══════════════════════════════════════════════════════════════════════════════

def build_story():
    story = []

    # ── COVER PAGE ─────────────────────────────────────────────────────────────
    story += [
        Spacer(1, 3*cm),
        Paragraph("Tourism AI Assistant", TITLE_STYLE),
        Paragraph("RAG System — Complete Educational Guide", SUBTITLE_STYLE),
        sp(2),
        HRFlowable(width="80%", thickness=3, color=C_ACCENT, spaceAfter=20),
        sp(1),
        Paragraph("A comprehensive course in building production RAG systems", SUBTITLE_STYLE),
        sp(3),
        Paragraph("Covers: Flask · LangChain · OpenAI · Qwen · ChromaDB · FAISS", S("Cov1",
            fontSize=12, fontName="Helvetica", textColor=C_GRAY, alignment=TA_CENTER)),
        sp(0.5),
        Paragraph("PyMuPDF · BM25 · Hybrid Retrieval · Docker · Pydantic", S("Cov2",
            fontSize=12, fontName="Helvetica", textColor=C_GRAY, alignment=TA_CENTER)),
        sp(4),
        Paragraph("For Computer Science students learning AI Engineering", S("Cov3",
            fontSize=11, fontName="Helvetica-Oblique", textColor=C_BLUE, alignment=TA_CENTER)),
        PageBreak(),
    ]

    # ── TABLE OF CONTENTS ──────────────────────────────────────────────────────
    story += [
        Paragraph("Table of Contents", CH_STYLE),
        HRFlowable(width="100%", thickness=2, color=C_ACCENT, spaceAfter=14),
    ]
    toc_entries = [
        ("Chapter 1",  "Introduction to the Project & RAG"),
        ("Chapter 2",  "Understanding the Architecture"),
        ("Chapter 3",  "Understanding the Project Structure"),
        ("Chapter 4",  "Learning Flask Through This Project"),
        ("Chapter 5",  "RAG Fundamentals"),
        ("Chapter 6",  "PDF Processing — PDFIngestion"),
        ("Chapter 7",  "Chunking Deep Dive — TextChunker"),
        ("Chapter 8",  "Embeddings Deep Dive — EmbeddingModel"),
        ("Chapter 9",  "Vector Databases — ChromaDB & FAISS"),
        ("Chapter 10", "LangChain in This Project"),
        ("Chapter 11", "OpenAI Integration — OpenAIModel"),
        ("Chapter 12", "Qwen Integration — QwenModel"),
        ("Chapter 13", "Retrieval Pipeline Walkthrough"),
        ("Chapter 14", "Function-by-Function Educational Explanation"),
        ("Chapter 15", "Class-by-Class Educational Explanation"),
        ("Chapter 16", "API Development — Routes & Schemas"),
        ("Chapter 17", "Complete Request Lifecycle"),
        ("Chapter 18", "Common Mistakes & Debugging"),
        ("Chapter 19", "Performance Optimisation"),
        ("Chapter 20", "Production Deployment — Docker"),
        ("Chapter 21", "Advanced Improvements"),
        ("Chapter 22", "Final Project Review"),
    ]
    for ch_label, ch_title in toc_entries:
        story.append(Paragraph(f"<b>{ch_label}:</b>  {ch_title}", TOC_STYLE))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 1 — Introduction
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 1: Introduction to the Project")
    story += [
        h2("1.1 What Is RAG?"),
        p("RAG stands for <b>Retrieval-Augmented Generation</b>. It is a technique that combines "
          "two powerful ideas: retrieving relevant information from a knowledge base, and then "
          "using a Large Language Model (LLM) to generate a natural-language answer based on "
          "what was retrieved."),
        p("Think of it this way: instead of relying solely on knowledge the LLM 'memorised' "
          "during training, RAG gives the model a 'cheat sheet' — a set of relevant passages "
          "pulled from your own documents — right before it answers. This solves one of the "
          "most critical problems with LLMs: <b>hallucination</b>."),
        sp(),
        h3("The Three-Step RAG Process"),
        flow_diagram([
            "1. User asks a question",
            "2. System retrieves relevant document chunks from the knowledge base",
            "3. LLM reads the chunks and generates a grounded answer",
        ], "RAG in Three Steps"),
        sp(),
        h2("1.2 Why Do Companies Use RAG?"),
        p("Large companies — from banks to hospitals to travel agencies — have enormous amounts "
          "of proprietary data locked in PDFs, databases, and internal wikis. GPT-4 was "
          "trained up to a certain date and knows nothing about your company's specific "
          "pricing, policies, or destinations. RAG bridges this gap."),
        sp(),
        diagram([
            ["Problem", "Traditional LLM", "RAG System"],
            ["Company-specific data", "❌ Unknown", "✅ Retrieved from documents"],
            ["Up-to-date information", "❌ Training cutoff", "✅ Always current if docs updated"],
            ["Hallucination risk", "❌ High", "✅ Low — answers grounded in sources"],
            ["Verifiable sources", "❌ None", "✅ Cites page & document"],
            ["Private knowledge", "❌ Exposed to training", "✅ Stays on-premise"],
        ], col_widths=[5*cm, 5*cm, 7*cm]),
        caption("Figure 1.1 — RAG vs. traditional LLM comparison"),
        sp(),
        h2("1.3 Why Does a Tourism Company Need RAG?"),
        p("Horizon Tours is a travel company with hundreds of destinations, hotels, tour "
          "packages, pricing tables, and visa requirements — all documented in PDFs and "
          "spreadsheets. Their customers ask questions like:"),
        b('"What are the available Dubai trips in December and what do they cost?"'),
        b('"Is a visa required for Egyptian nationals travelling to Thailand?"'),
        b('"Which hotels in Paris are included in the luxury package?"'),
        p("A traditional rule-based chatbot would require thousands of manually-coded "
          "question-answer pairs. A RAG system instead:"),
        b("1. Ingests the company's PDF knowledge base automatically."),
        b("2. Converts every paragraph into a searchable vector."),
        b("3. At query time, retrieves the most relevant paragraphs."),
        b("4. Passes them to GPT-4 or Qwen to generate a precise, cited answer."),
        sp(),
        h2("1.4 Traditional Chatbot vs. RAG Chatbot"),
        diagram([
            ["Feature", "Traditional Chatbot", "RAG Chatbot"],
            ["Knowledge source", "Hand-written rules", "Live PDF knowledge base"],
            ["Adding new info", "Re-code by developer", "Upload a PDF"],
            ["Answer accuracy", "Pattern-matched", "Context-grounded"],
            ["Hallucination", "Low (rigid)", "Very low (cited)"],
            ["Multilingual", "Requires translation rules", "Automatic (model handles it)"],
            ["Maintenance", "High — every change needs code", "Low — upload new docs"],
        ], col_widths=[4.5*cm, 5.5*cm, 7*cm]),
        caption("Figure 1.2 — Traditional chatbot vs. RAG chatbot"),
        sp(),
        h2("1.5 The Horizon Tours RAG System"),
        p("The project you are studying is a <b>production-grade RAG system</b> built for "
          "a tourism company called Horizon Tours. It exposes a REST API built with Flask, "
          "supports two LLM backends (OpenAI and Qwen), two vector stores (ChromaDB and FAISS), "
          "five embedding models, hybrid BM25+dense retrieval, cross-encoder reranking, "
          "multilingual support (English + Arabic), and Docker deployment."),
        p("By the end of this guide, you will be able to rebuild it from scratch, understand "
          "every design decision, and extend it with advanced features."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 2 — Architecture
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 2: Understanding the Architecture")
    story += [
        h2("2.1 The Big Picture"),
        p("Before diving into code, let us understand the system from 30,000 feet. The "
          "Tourism RAG System is made of two distinct pipelines: the <b>Ingestion Pipeline</b> "
          "(run once when a PDF is uploaded) and the <b>Query Pipeline</b> (run for every "
          "user question)."),
        sp(),
        h3("Ingestion Pipeline"),
        flow_diagram([
            "PDF File (data/*.pdf)",
            "PDFIngestion.extract_text()  →  raw page text",
            "PDFIngestion.clean_text()    →  normalised text",
            "TextChunker.chunk_text()     →  list of 1000-char chunks",
            "EmbeddingModel.embed_documents()  →  float32 vectors",
            "ChromaStore / FAISSStore.add_documents()  →  persisted index",
        ], "Ingestion Pipeline"),
        sp(),
        h3("Query Pipeline"),
        flow_diagram([
            "User Question (HTTP POST /chat)",
            "EmbeddingModel.embed_query()  →  query vector",
            "ChromaStore.query()  →  top-K dense results",
            "BM25Okapi.get_scores()  →  top-K sparse results",
            "Reciprocal Rank Fusion  →  merged ranked list",
            "CrossEncoder.predict()  →  reranked top-3 docs",
            "RAGGenerator.build_prompt()  →  context-injected prompt",
            "OpenAIModel / QwenModel  →  natural language answer",
            "JSON Response with answer + sources",
        ], "Query Pipeline"),
        sp(),
        h2("2.2 Component Responsibilities"),
        diagram([
            ["Component", "File", "Input", "Output"],
            ["PDFIngestion", "rag/ingestion.py", "PDF file path", "List of page dicts"],
            ["TextChunker", "rag/chunking.py", "Page dicts", "List of chunk dicts"],
            ["EmbeddingModel", "rag/embeddings.py", "Text strings", "float32 numpy arrays"],
            ["ChromaStore", "vectorstore/chroma_store.py", "Chunks + vectors", "Persisted DB"],
            ["FAISSStore", "vectorstore/faiss_store.py", "Chunks + vectors", "Persisted index"],
            ["HybridRetriever", "rag/retrieval.py", "Query string", "Ranked doc list"],
            ["RAGGenerator", "rag/generator.py", "Question + docs", "Answer dict"],
            ["OpenAIModel", "models/openai_loader.py", "Prompt string", "Answer + usage"],
            ["QwenModel", "models/qwen_loader.py", "Prompt string", "Answer + usage"],
            ["ModelRegistry", "rag/generator.py", "Model name", "Loaded model instance"],
            ["Flask API", "api/routes.py", "HTTP request", "HTTP JSON response"],
        ], col_widths=[3.5*cm, 4.5*cm, 4.5*cm, 5*cm]),
        caption("Figure 2.1 — All system components with inputs/outputs"),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 3 — Project Structure
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 3: Understanding the Project Structure")
    story += [
        h2("3.1 Folder Map"),
        code(
"""Tourism_RAG_Project/
│
├── app.py                    ← Flask application factory & startup
├── config.py                 ← All configuration (env vars + defaults)
├── requirements.txt          ← Python dependencies
├── Dockerfile                ← Container build instructions
├── docker-compose.yml        ← Multi-service orchestration
├── .env.example              ← Environment variable template
│
├── api/                      ← HTTP layer
│   ├── routes.py             ← Flask route handlers (endpoints)
│   └── schemas.py            ← Pydantic request/response models
│
├── rag/                      ← Core RAG logic
│   ├── ingestion.py          ← PDF text extraction & cleaning
│   ├── chunking.py           ← Text splitting into chunks
│   ├── embeddings.py         ← Embedding model wrapper
│   ├── retrieval.py          ← Hybrid retrieval + reranking
│   └── generator.py          ← Prompt building + LLM generation
│
├── models/                   ← LLM loaders
│   ├── openai_loader.py      ← OpenAI API wrapper
│   └── qwen_loader.py        ← Qwen local model wrapper
│
├── vectorstore/              ← Vector database backends
│   ├── chroma_store.py       ← ChromaDB implementation
│   └── faiss_store.py        ← FAISS implementation
│
├── data/                     ← PDF knowledge base files
│   └── Horizon_Tours_Complete_Knowledge_Base_2025.pdf
│
├── vectorstore_data/         ← Persisted vector indices (auto-created)
│   ├── chroma_db/
│   └── faiss_db/
│
├── evaluation/               ← RAG quality metrics
│   ├── metrics.py
│   └── benchmark.py
│
├── tests/                    ← Automated tests
│   ├── test_ingestion.py
│   ├── test_embeddings.py
│   ├── test_retrieval.py
│   └── test_api.py
│
└── scripts/                  ← Developer utilities
    ├── check_config.py
    ├── test_startup.py
    └── embedding_benchmark.py"""),
        sp(),
        h2("3.2 Why Each Folder Exists"),
        h3("api/ — The HTTP Layer"),
        p("The <b>api/</b> folder separates HTTP concerns from RAG logic. This is critical "
          "for testability: you can test your RAG pipeline without starting a web server, "
          "and you can test your API without worrying about LLM behaviour."),
        b("routes.py — defines URL endpoints and handles HTTP in/out"),
        b("schemas.py — validates every request and shapes every response using Pydantic"),
        sp(),
        h3("rag/ — The Brain"),
        p("This is where all the intelligence lives. Every file has exactly one responsibility. "
          "This principle — <b>Single Responsibility</b> — is the reason the code is "
          "maintainable. If you need to swap the PDF extractor, you only touch ingestion.py. "
          "If you need to change how chunks are built, you only touch chunking.py."),
        sp(),
        h3("models/ — The LLM Adapters"),
        p("Separating model loaders from the RAG logic means you can add a new LLM provider "
          "(e.g., Anthropic Claude, Mistral) by adding one file here — without touching "
          "anything in rag/ or api/."),
        sp(),
        h3("vectorstore/ — The Memory"),
        p("The vector database is what makes RAG fast. By abstracting it behind ChromaStore "
          "and FAISSStore with an identical interface (.add_documents, .query, .count), "
          "you can switch backends via a single environment variable."),
        sp(),
        h3("config.py — The Single Source of Truth"),
        p("Every setting — chunk size, top-K, model names, API keys, paths — lives in "
          "config.py. The file reads from environment variables with safe defaults. "
          "This means you never hard-code values in business logic."),
        note("If you find yourself writing a number directly inside rag/ or api/, that "
             "number belongs in config.py instead."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 4 — Flask
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 4: Learning Flask Through This Project")
    story += [
        h2("4.1 What Is Flask?"),
        p("Flask is a lightweight Python web framework. A <b>web framework</b> gives you "
          "the tools to receive HTTP requests and send HTTP responses without worrying "
          "about low-level socket programming."),
        p("When a user sends a POST request to /chat from Postman, curl, or a mobile app, "
          "Flask receives it, routes it to the right Python function, that function runs "
          "the RAG pipeline, and Flask sends back a JSON response. That is the entire job "
          "of Flask in this system."),
        sp(),
        h2("4.2 The Application Factory Pattern"),
        p("Instead of creating the Flask app at module level, this project uses an "
          "<b>Application Factory</b> — a function called <i>create_app()</i> that builds "
          "and returns the app. This is the recommended Flask pattern for production systems."),
        h4("Why use a factory instead of app = Flask(__name__) at module level?"),
        b("You can create multiple app instances with different configs (e.g., test vs. prod)."),
        b("All heavy objects (embedding model, vector store) are created once inside "
          "create_app() and attached to the app, not re-created on every request."),
        b("Blueprints can be registered cleanly."),
        sp(),
        code(
"""# app.py — Application factory (simplified)

def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = config.SECRET_KEY

    CORS(app)  # Allow cross-origin requests (browser clients)

    # Build all heavy components once
    embedding_model = get_embedding_model(config.DEFAULT_EMBEDDING_MODEL)
    vector_store = ChromaStore()
    retriever = HybridRetriever(vector_store=vector_store,
                                 embedding_model=embedding_model)
    rag_generator = RAGGenerator()

    # Attach to app context — accessible via current_app.xxx in routes
    app.vector_store = vector_store
    app.retriever = retriever
    app.rag_generator = rag_generator

    # Register routes blueprint
    app.register_blueprint(api_bp)

    return app"""),
        sp(),
        h2("4.3 Blueprints"),
        p("A Flask <b>Blueprint</b> is a collection of routes that can be registered onto "
          "an app. In this project, all routes live in <i>api/routes.py</i> under a "
          "Blueprint named <i>api</i>. This keeps app.py clean — it only builds the app, "
          "it does not define routes."),
        code(
"""# api/routes.py
bp = Blueprint("api", __name__)

@bp.route("/chat", methods=["POST"])
def chat():
    ...

# app.py
app.register_blueprint(api_bp)   # mounts all routes from the blueprint"""),
        sp(),
        h2("4.4 current_app and the App Context"),
        p("Flask uses a <b>context</b> system to make the app available inside route "
          "handlers without passing it as a parameter. The global object <i>current_app</i> "
          "always refers to the active Flask app during a request."),
        p("This is why route handlers can access <i>current_app.retriever</i> even though "
          "retriever was defined in create_app() — because create_app() attached it as "
          "an attribute of the app object."),
        code(
"""# Inside a route handler:
from flask import current_app

@bp.route("/chat", methods=["POST"])
def chat():
    # Access the retriever that was set up in create_app()
    retriever = current_app.retriever
    docs = retriever.retrieve_documents(query=question)"""),
        sp(),
        h2("4.5 Request and Response Flow"),
        flow_diagram([
            "Client sends HTTP POST to /chat with JSON body",
            "Flask matches URL to the chat() function (via @bp.route)",
            "request.get_json() parses the body",
            "Pydantic ChatRequest.model_validate() validates the data",
            "RAG pipeline runs (retriever + generator)",
            "jsonify(result) serialises the dict to JSON",
            "Flask sends HTTP 200 response with JSON body",
        ], "Flask Request Lifecycle"),
        sp(),
        h2("4.6 The Pydantic Schemas (schemas.py)"),
        p("Every endpoint validates its input with a Pydantic model. If the client sends "
          "an empty question or an unknown model name, Pydantic raises a ValidationError "
          "which is caught and returned as a 422 Unprocessable Entity response."),
        code(
"""# api/schemas.py

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4096)
    model:    Optional[str] = None    # override active model
    top_k:    Optional[int] = Field(None, ge=1, le=20)

    @field_validator("question")
    @classmethod
    def strip_question(cls, v: str) -> str:
        return v.strip()   # remove leading/trailing whitespace

# Usage in route:
payload = ChatRequest.model_validate(request.get_json() or {})
# payload.question is now guaranteed non-empty and ≤ 4096 chars"""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 5 — RAG Fundamentals
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 5: RAG Fundamentals")
    story += [
        h2("5.1 The Core Problem RAG Solves"),
        p("LLMs like GPT-4 are trained on text scraped from the internet up to a certain "
          "date. They know about Shakespeare and quantum physics, but they know nothing "
          "about Horizon Tours' pricing, nothing about a new Dubai itinerary launched last "
          "month, and nothing about your internal refund policy."),
        p("Worse, if you ask GPT-4 something it does not know, it will <b>hallucinate</b> "
          "— confidently generate plausible-sounding but completely made-up facts. For a "
          "tourism chatbot, hallucinating visa requirements could send customers to jail."),
        sp(),
        h2("5.2 What Are Embeddings?"),
        p("An <b>embedding</b> is a mathematical representation of text as a list of "
          "numbers (a vector). The key insight is that semantically similar texts have "
          "similar vectors — their vectors are 'close' in high-dimensional space."),
        p("Analogy: imagine a map of the world. Cities in the same country are close "
          "together. Similarly, chunks of text about 'Dubai hotels' are close to queries "
          "about 'accommodation in UAE', even if they share no keywords."),
        sp(),
        diagram([
            ["Text", "Embedding (simplified 4D)", "Meaning cluster"],
            ['"Dubai luxury hotel"', "[0.82, 0.31, 0.71, 0.44]", "Hotels / UAE"],
            ['"5-star accommodation UAE"', "[0.79, 0.34, 0.69, 0.41]", "Hotels / UAE"],
            ['"Paris Eiffel Tower tour"', "[0.12, 0.88, 0.22, 0.91]", "Tourism / France"],
            ['"visa requirements Egypt"', "[0.33, 0.21, 0.88, 0.12]", "Travel docs"],
        ], col_widths=[5*cm, 6*cm, 5.5*cm]),
        caption("Figure 5.1 — Similar texts produce similar vectors"),
        sp(),
        h2("5.3 Vector Search"),
        p("Once all document chunks are converted to vectors and stored in a vector "
          "database, a query can be answered by:"),
        b("1. Converting the query to a vector using the same embedding model."),
        b("2. Finding the document vectors closest to the query vector."),
        b("3. Returning those documents as context."),
        p("'Closest' is measured by <b>cosine similarity</b> — the cosine of the angle "
          "between two vectors. A cosine similarity of 1.0 means identical meaning; "
          "0.0 means unrelated."),
        sp(),
        h2("5.4 Context Injection"),
        p("After retrieval, the system builds a prompt that looks like this:"),
        code(
"""You are a Tourism AI Assistant. Answer ONLY using the CONTEXT below.

CONTEXT:
[Source 1: Horizon_Tours_KB.pdf, page 23, relevance=0.91]
Horizon Tours offers three Dubai packages in December: 'Winter Sun' (5 nights,
$1,200 per person), 'Desert Adventure' (7 nights, $1,800), and 'Luxury Escape'
(4 nights at Burj Al Arab, $4,500). All packages include flights from Cairo.

QUESTION: What Dubai trips are available in December?

ANSWER:"""),
        p("The LLM now generates its answer strictly from the injected context. If the "
          "answer is not in the context, the system prompt instructs it to say so rather "
          "than hallucinate."),
        sp(),
        h2("5.5 The RAG Quality Triangle"),
        diagram([
            ["Dimension", "Question", "Measured By"],
            ["Faithfulness", "Does the answer come from the context?", "N-gram overlap"],
            ["Context Precision", "Are retrieved chunks relevant?", "Ground-truth overlap"],
            ["Context Recall", "Was all needed info retrieved?", "N-gram coverage"],
            ["Answer Relevancy", "Does the answer address the question?", "Cosine similarity"],
        ], col_widths=[4.5*cm, 7*cm, 5*cm]),
        caption("Figure 5.2 — Four dimensions of RAG quality (evaluation/metrics.py)"),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 6 — PDF Processing
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 6: PDF Processing — rag/ingestion.py")
    story += [
        h2("6.1 Why PDFs Cannot Be Sent Directly to an LLM"),
        p("A PDF is a binary format designed for printing, not for reading by machines. "
          "It stores text as a mix of encoded characters, fonts, and page layout instructions. "
          "If you open a PDF in a text editor you see gibberish. Even if you could extract "
          "the text, a 100-page PDF would contain ~50,000 words — far more than most LLMs "
          "can process in one request (context window limit)."),
        p("Therefore, we must: (1) extract the text, (2) clean it, (3) split it into "
          "manageable chunks. This is what rag/ingestion.py handles."),
        sp(),
        h2("6.2 The PDFIngestion Class"),
        p("PDFIngestion uses <b>PyMuPDF</b> (imported as <i>fitz</i>), one of the fastest "
          "and most accurate PDF text extraction libraries available in Python."),
        sp(),
        h3("extract_text(pdf_path) → List[Dict]"),
        p("<b>What it does:</b> Opens the PDF and extracts raw text from each page."),
        p("<b>Input:</b> A file path string pointing to a PDF."),
        p("<b>Output:</b> A list of dicts — one per page — containing: page_number, text, "
          "source (filename), source_path, width, height."),
        p("<b>Why page dicts?</b> By keeping the page number and source filename attached "
          "to every piece of text, we can later cite exactly which page an answer came from."),
        code(
"""def extract_text(self, pdf_path: str) -> List[Dict[str, Any]]:
    doc = fitz.open(str(path))        # open PDF with PyMuPDF
    for idx, page in enumerate(doc):
        raw = page.get_text("text")   # extract plain text
        pages.append({
            "page_number": idx + 1,
            "text": raw,
            "source": path.name,      # e.g. "Horizon_Tours_KB.pdf"
            "width": page.rect.width,
            "height": page.rect.height,
        })
    doc.close()

# Example output for page 1:
{
  "page_number": 1,
  "text": "Horizon Tours — Dubai Packages\\nWinter Sun: 5 nights $1,200...",
  "source": "Horizon_Tours_KB.pdf",
  "width": 595.0,
  "height": 842.0
}"""),
        sp(),
        h3("clean_text(text) → str"),
        p("<b>What it does:</b> Normalises raw PDF text using four regex operations."),
        p("<b>Why cleaning is needed:</b> Raw PDF extraction often produces extra spaces, "
          "hyphenated line breaks (where a word is split across two lines), invisible "
          "characters, and repeated blank lines. These confuse embedding models and waste tokens."),
        code(
"""# The four cleaning steps:

# 1. Re-join hyphenated line-breaks: "infor-\\nmation" → "information"
text = self._HYPHEN_BREAK.sub(r"\\1", text)

# 2. Strip non-printable chars (keep ASCII + Arabic Unicode block)
text = self._CLEAN_PATTERN.sub("", text)

# 3. Collapse multiple spaces: "Dubai    hotels" → "Dubai hotels"
text = self._MULTI_SPACE.sub(" ", text)

# 4. Collapse 3+ newlines into 2: preserve paragraph breaks only
text = self._MULTI_NEWLINE.sub("\\n\\n", text)"""),
        sp(),
        h3("process_pdf(pdf_path) → List[Dict]"),
        p("<b>What it does:</b> Orchestrates the full ingestion pipeline: extract → clean "
          "→ filter empty pages → return cleaned page records."),
        p("<b>What would happen without it?</b> Chunks would contain garbage characters, "
          "duplicate whitespace, and broken words — degrading embedding quality and "
          "producing incoherent context for the LLM."),
        note("Pages with fewer than 20 characters after cleaning are skipped. These are "
             "typically blank pages, page separators, or pages containing only page numbers."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 7 — Chunking
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 7: Chunking Deep Dive — rag/chunking.py")
    story += [
        h2("7.1 What Is Chunking and Why Does It Matter?"),
        p("After extraction, we have full page text — often 1,000-3,000 characters per page. "
          "Embedding models have a maximum input length (typically 512 tokens ≈ 2,000 "
          "characters). Vector databases work best with focused, specific chunks. And "
          "the LLM's context window is finite."),
        p("Chunking splits pages into smaller, overlapping text segments called <b>chunks</b>. "
          "Each chunk becomes one unit that can be embedded, stored, retrieved, and "
          "injected into a prompt."),
        sp(),
        h2("7.2 Chunk Size Trade-offs"),
        diagram([
            ["Chunk Size", "Pros", "Cons", "Best For"],
            ["Small (200 chars)", "Very precise", "Loses context", "FAQ-style data"],
            ["Medium (1000 chars)", "Balanced precision/context", "Moderate noise", "General documents"],
            ["Large (3000 chars)", "Rich context", "Noisy, slower embed", "Long narratives"],
        ], col_widths=[3*cm, 4.5*cm, 4.5*cm, 4.5*cm]),
        caption("Figure 7.1 — Chunk size trade-offs"),
        sp(),
        p("This project uses <b>CHUNK_SIZE=1000</b> characters with <b>CHUNK_OVERLAP=200</b> "
          "characters. These defaults were chosen to balance precision and context for "
          "tourism documentation."),
        sp(),
        h2("7.3 Chunk Overlap — The Sliding Window"),
        p("Overlap means consecutive chunks share 200 characters. Without overlap, a "
          "sentence that spans the boundary between two chunks would be split — half in "
          "chunk N, half in chunk N+1. Neither chunk would contain the complete sentence "
          "and retrieval would miss it."),
        code(
"""# Visual example of overlap:

Page text (simplified):
"Dubai is a city... [200 chars overlap] ...Winter Sun package includes..."
                                        ↑________________________↑
                                   This region appears in BOTH chunk 1 and chunk 2

Chunk 1: "Dubai is a city in the UAE. Horizon Tours offers three packages..."
                                                        ^overlap starts here^
Chunk 2:              "...Horizon Tours offers three packages. Winter Sun is..."
         ^overlap text^"""),
        sp(),
        h2("7.4 The RecursiveCharacterTextSplitter"),
        p("LangChain's <b>RecursiveCharacterTextSplitter</b> is used because it tries "
          "to split at natural boundaries. The separator hierarchy is:"),
        b("1. Double newline (\\\\n\\\\n) — paragraph boundaries — tried first"),
        b("2. Single newline (\\\\n) — line boundaries"),
        b("3. Period-space ('. ') — sentence boundaries"),
        b("4. Comma, space, empty string — last resort"),
        p("This means the splitter prefers to cut between paragraphs, then between "
          "sentences, and only splits mid-word as a last resort. This preserves "
          "semantic coherence within each chunk."),
        sp(),
        h2("7.5 Chunk Metadata"),
        p("Every chunk carries full provenance metadata. This is what allows the API "
          "to cite 'Source: Horizon_Tours_KB.pdf, page 23' in its response."),
        code(
"""# A chunk dict looks like this:
{
    "text": "Winter Sun package: 5 nights in Dubai, $1,200 per person...",
    "chunk_id": "a3f8b2c1d4e5",  # deterministic MD5-based ID
    "chunk_index": 47,             # global position across all pages
    "local_chunk_index": 2,        # position within the page
    "page_number": 23,
    "source": "Horizon_Tours_KB.pdf",
    "source_path": "/app/data/Horizon_Tours_KB.pdf",
    "char_start": 2140,            # character offset in original page text
    "char_end": 3140,
}"""),
        sp(),
        h2("7.6 The _make_chunk_id Function"),
        p("Chunk IDs are generated deterministically using MD5 hashing of the "
          "source filename, page number, and local chunk index:"),
        code(
"""def _make_chunk_id(source: str, page_num: int, local_idx: int) -> str:
    raw = f"{source}::p{page_num}::c{local_idx}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]

# Example: "Horizon_Tours_KB.pdf::p23::c2" → "a3f8b2c1d4e5"

# Why deterministic?
# If you re-ingest the same PDF, the same chunk gets the same ID.
# ChromaDB uses upsert — it UPDATES an existing document if the ID
# already exists, rather than creating a duplicate."""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 8 — Embeddings
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 8: Embeddings Deep Dive — rag/embeddings.py")
    story += [
        h2("8.1 What Are Embeddings? (Deep Explanation)"),
        p("An embedding model is a neural network trained to map text to a fixed-length "
          "vector in a way that captures meaning. Two texts with the same meaning get "
          "vectors that are close together; unrelated texts get vectors that are far apart."),
        p("OpenAI's text-embedding-3-small produces 1536-dimensional vectors. BAAI/bge-large "
          "produces 1024-dimensional vectors. You can think of each dimension as an "
          "abstract semantic feature — though no individual dimension has a human-readable "
          "meaning. The combination of all dimensions encodes the full semantic meaning "
          "of the text."),
        sp(),
        h2("8.2 The EmbeddingModel Class"),
        p("This class provides a <b>unified interface</b> for both OpenAI and HuggingFace "
          "embedding models. The rest of the system calls embed_query() and "
          "embed_documents() without knowing which provider is behind them."),
        sp(),
        h3("__init__(model_name)"),
        p("Looks up the model in config.EMBEDDING_MODELS (a registry dict), reads its "
          "provider, dimension, and prefix configuration, then calls _load() to "
          "instantiate the actual model client."),
        sp(),
        h3("embed_documents(texts) → ndarray of shape (N, dim)"),
        p("Embeds a list of document passages. For BGE and E5 models, prepends "
          "a 'passage: ' prefix as required by the model's training protocol."),
        code(
"""# For BAAI/bge-large-en-v1.5 — no prefix needed for passages
em = EmbeddingModel("BAAI/bge-large-en-v1.5")
vecs = em.embed_documents(["Dubai has luxury hotels", "Paris is in France"])
# vecs.shape → (2, 1024)
# vecs[0] is the 1024-dim vector for "Dubai has luxury hotels"

# For intfloat/e5-large-v2 — requires "passage: " prefix
# The model was trained with this prefix to distinguish doc vs. query
# embed_documents() adds "passage: " automatically
vecs = em.embed_documents(["Dubai has luxury hotels"])
# internally sends: "passage: Dubai has luxury hotels" to the model"""),
        sp(),
        h3("embed_query(query) → ndarray of shape (dim,)"),
        p("Embeds a single query string. For E5 models, prepends 'query: ' prefix. "
          "This prefix difference is important — the model was trained to recognise "
          "the asymmetry between a question and a document passage."),
        sp(),
        h2("8.3 Available Embedding Models"),
        diagram([
            ["Model", "Provider", "Dims", "Use Case"],
            ["text-embedding-3-small", "OpenAI API", "1536", "Fast, cost-effective"],
            ["text-embedding-3-large", "OpenAI API", "3072", "Highest OpenAI quality"],
            ["BAAI/bge-large-en-v1.5", "HuggingFace", "1024", "Top open-source English"],
            ["intfloat/e5-large-v2", "HuggingFace", "1024", "Strong English, prefixed"],
            ["intfloat/multilingual-e5-large", "HuggingFace", "1024", "Arabic + English + 100 langs"],
        ], col_widths=[5.5*cm, 3.5*cm, 2*cm, 5.5*cm]),
        caption("Figure 8.1 — Available embedding models and their characteristics"),
        sp(),
        h2("8.4 The Singleton Cache"),
        p("Embedding models are heavy: BAAI/bge-large-en-v1.5 downloads ~1.3 GB of model "
          "weights. Loading it once and reusing it is critical for performance."),
        code(
"""# rag/embeddings.py
_embedding_cache: dict = {}

def get_embedding_model(model_name=None) -> EmbeddingModel:
    key = model_name or config.DEFAULT_EMBEDDING_MODEL
    if key not in _embedding_cache:
        _embedding_cache[key] = EmbeddingModel(key)  # load ONCE
    return _embedding_cache[key]  # return cached instance every time after

# First call: downloads model, takes 10-30 seconds
model = get_embedding_model("BAAI/bge-large-en-v1.5")

# All subsequent calls: returns instantly from cache
model = get_embedding_model("BAAI/bge-large-en-v1.5")  # fast!"""),
        sp(),
        h2("8.5 Why L2 Normalisation Matters"),
        p("Before storing vectors in FAISS, they are L2-normalised (divided by their "
          "length to become unit vectors). After normalisation, the inner product of two "
          "vectors equals their cosine similarity. This is why FAISSStore uses "
          "IndexFlatIP (Inner Product) and gets cosine similarity behaviour."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 9 — Vector Databases
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 9: Vector Databases — ChromaDB & FAISS")
    story += [
        h2("9.1 Why SQL Databases Are Not Enough"),
        p("A traditional SQL database stores rows and supports queries like "
          "'WHERE price < 1000'. It cannot answer 'find documents semantically "
          "similar to this query vector'. You cannot do nearest-neighbour search in SQL "
          "without full table scans — which would take minutes on thousands of vectors."),
        p("Vector databases are purpose-built for one operation: given a query vector, "
          "find the K nearest stored vectors as fast as possible."),
        sp(),
        h2("9.2 ChromaStore — vectorstore/chroma_store.py"),
        p("<b>ChromaDB</b> is an open-source, embedded vector database with persistence. "
          "'Embedded' means it runs in the same process as your Python app — no separate "
          "server to manage. Data is persisted to a SQLite file in vectorstore_data/chroma_db/."),
        sp(),
        h3("add_documents(chunks, embeddings)"),
        p("Uses ChromaDB's <b>upsert</b> operation — it inserts new documents or updates "
          "existing ones with the same ID. This means re-ingesting the same PDF is safe: "
          "it will not create duplicates."),
        code(
"""# ChromaDB stores 4 things per chunk:
# 1. id (chunk_id string)       — unique identifier
# 2. embedding (list of floats) — the vector
# 3. document (text string)     — the chunk text
# 4. metadata (dict)            — source, page_number, etc.

self._collection.upsert(
    ids=["a3f8b2c1d4e5"],
    embeddings=[[0.82, 0.31, 0.71, ...]],  # 1024 floats
    documents=["Winter Sun package: 5 nights in Dubai..."],
    metadatas=[{"source": "Horizon_Tours_KB.pdf", "page_number": 23}]
)"""),
        sp(),
        h3("query(query_embedding, top_k)"),
        p("Returns the top-K most similar chunks using ChromaDB's built-in cosine "
          "similarity search (HNSW algorithm). ChromaDB returns distances (0=identical, "
          "2=opposite). The code converts distance to similarity: score = 1.0 - distance."),
        sp(),
        h2("9.3 FAISSStore — vectorstore/faiss_store.py"),
        p("<b>FAISS</b> (Facebook AI Similarity Search) is a library for efficient "
          "similarity search, developed by Meta. It is faster than ChromaDB for "
          "pure vector search but does not have a built-in metadata store — "
          "FAISSStore handles metadata via a parallel list and pickle file."),
        sp(),
        h3("IndexFlatIP — Exact Search"),
        p("This project uses IndexFlatIP (Inner Product with flat/exact search). "
          "'Flat' means every query compares against every stored vector — no "
          "approximation. This gives exact nearest neighbours at the cost of O(N) "
          "time per query. For most RAG systems (< 100,000 chunks), this is fast enough."),
        sp(),
        h2("9.4 ChromaDB vs. FAISS Comparison"),
        diagram([
            ["Feature", "ChromaDB", "FAISS"],
            ["Metadata storage", "Built-in SQLite", "Manual (pickle file)"],
            ["Persistence", "Automatic", "Manual save() call"],
            ["Search algorithm", "HNSW (approximate)", "Flat (exact)"],
            ["Speed at 10k chunks", "Very fast", "Very fast"],
            ["Speed at 1M+ chunks", "Good (HNSW)", "Slower (exact scan)"],
            ["Setup complexity", "Very easy", "Easy"],
            ["Best for", "Production with metadata", "Speed-critical research"],
        ], col_widths=[5*cm, 5.5*cm, 5.5*cm]),
        caption("Figure 9.1 — ChromaDB vs. FAISS comparison"),
        sp(),
        h2("9.5 Switching Backends"),
        p("The vector store backend is controlled entirely by the VECTOR_STORE_BACKEND "
          "environment variable. Both classes expose an identical interface: "
          "add_documents(), query(), count(), reset(), list_sources(). "
          "This is the <b>Strategy Pattern</b> — interchangeable implementations behind "
          "a common interface."),
        code(
"""# .env
VECTOR_STORE_BACKEND=faiss    # or "chroma"

# app.py — picks the right backend at startup:
if config.VECTOR_STORE_BACKEND == "faiss":
    vector_store = FAISSStore(dimension=embedding_model.dimension)
else:
    vector_store = ChromaStore()"""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 10 — LangChain
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 10: LangChain in This Project")
    story += [
        h2("10.1 What Is LangChain?"),
        p("LangChain is a Python framework for building applications with LLMs. It provides "
          "standard abstractions for document loaders, text splitters, embedding models, "
          "vector stores, retrievers, prompt templates, and chains."),
        p("Think of LangChain as a collection of Lego bricks — each brick solves one "
          "specific problem (loading PDFs, splitting text, running prompts). You assemble "
          "the bricks into your application."),
        sp(),
        h2("10.2 What LangChain Components Are Used Here"),
        diagram([
            ["Component", "Module", "Used In"],
            ["RecursiveCharacterTextSplitter", "langchain_text_splitters", "rag/chunking.py"],
        ], col_widths=[6*cm, 6*cm, 5.5*cm]),
        sp(),
        h3("RecursiveCharacterTextSplitter — The Core LangChain Usage"),
        p("This is the primary LangChain component used directly in this project. "
          "It implements the hierarchical splitting strategy described in Chapter 7."),
        code(
"""from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\\n\\n", "\\n", ". ", "! ", "? ", ", ", " ", ""],
    length_function=len,
)

# Usage:
chunks = splitter.split_text("Dubai is a city... long text ...")
# Returns: ["Dubai is a city...", "...package includes...", ...]"""),
        sp(),
        h2("10.3 Why Not Use More of LangChain?"),
        p("LangChain provides its own vector store wrappers, retriever classes, "
          "and chain abstractions. This project deliberately implements its own "
          "ChromaStore, FAISSStore, HybridRetriever, and RAGGenerator rather than "
          "using LangChain's built-in equivalents. Why?"),
        b("Educational clarity: custom code is easier to understand than LangChain's "
          "abstraction layers."),
        b("Full control: hybrid BM25+dense retrieval is easier to implement from "
          "scratch than to configure through LangChain's retriever interfaces."),
        b("No framework lock-in: the system is easier to migrate to other tools."),
        note("In a production team setting, using LangChain's full stack is often "
             "preferable for speed of development and ecosystem compatibility."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 11 — OpenAI Integration
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 11: OpenAI Integration — models/openai_loader.py")
    story += [
        h2("11.1 OpenAI API Fundamentals"),
        p("OpenAI provides a REST API for accessing GPT models. The Python client "
          "library wraps this API. Every call sends a list of messages and receives "
          "a generated completion. You are billed per token."),
        sp(),
        diagram([
            ["Model", "Context Window", "Max Output", "Best For"],
            ["gpt-4.1-mini", "1,047,576 tokens", "4,096 tokens", "Fast production RAG"],
            ["gpt-4o", "128,000 tokens", "4,096 tokens", "Multimodal tasks"],
            ["gpt-4.1", "1,047,576 tokens", "8,192 tokens", "Complex reasoning"],
        ], col_widths=[4*cm, 4.5*cm, 3.5*cm, 5.5*cm]),
        caption("Figure 11.1 — OpenAI models used in this project"),
        sp(),
        h2("11.2 The OpenAIModel Class"),
        h3("__init__(model_name, temperature, max_tokens)"),
        p("Creates an OpenAI client instance. Validates that an API key is set. "
          "Temperature of 0.3 (set in config) produces mostly consistent, factual "
          "answers with a little variation — good for a customer-facing chatbot."),
        sp(),
        h3("generate(prompt, system_message, stream) → dict"),
        p("The core generation method. Builds the message list and calls "
          "client.chat.completions.create(). Returns a dict with 'answer', "
          "'model', and 'usage' (token counts)."),
        code(
"""# Message format for OpenAI:
messages = [
    {"role": "system", "content": "You are a Tourism AI..."},  # optional
    {"role": "user",   "content": "Full RAG prompt with context + question"}
]

response = client.chat.completions.create(
    model="gpt-4.1-mini",
    messages=messages,
    temperature=0.3,
    max_tokens=1024,
)

answer = response.choices[0].message.content.strip()
usage  = response.usage  # prompt_tokens, completion_tokens, total_tokens"""),
        sp(),
        h3("Retry Logic with tenacity"),
        p("The @retry decorator automatically retries on RateLimitError and "
          "APIConnectionError — the two most common transient failures when "
          "calling OpenAI under load."),
        code(
"""@retry(
    retry=retry_if_exception_type((RateLimitError, APIConnectionError)),
    wait=wait_exponential(multiplier=1, min=2, max=30),  # 2s, 4s, 8s, 16s, 30s
    stop=stop_after_attempt(4),    # give up after 4 attempts
)
def generate(self, prompt: str, ...) -> dict:
    ...  # if this raises RateLimitError, tenacity waits and retries"""),
        sp(),
        h2("11.3 Tokens and Context Windows"),
        p("A <b>token</b> is roughly 4 characters or 0.75 words in English. "
          "Sending a large context to the LLM costs tokens. The system limits context "
          "via MAX_CONTEXT_TOKENS (default 3000) in config.py."),
        p("The ingested chunks (3 × ~1000 chars each = ~3000 chars = ~750 tokens), "
          "plus the system prompt (~200 tokens), plus the question (~50 tokens) "
          "fits comfortably within gpt-4.1-mini's 1M context window."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 12 — Qwen Integration
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 12: Qwen Integration — models/qwen_loader.py")
    story += [
        h2("12.1 What Is Qwen?"),
        p("Qwen (pronounced 'chwen') is a family of open-source LLMs developed by Alibaba "
          "Cloud. Unlike OpenAI's models, Qwen models can be downloaded and run "
          "locally — meaning your data never leaves your server."),
        p("This is critical for enterprises with strict data privacy requirements: "
          "a tourism company storing customer passport details, for example, would not "
          "want to send that data to an external API."),
        sp(),
        h2("12.2 Supported Qwen Models"),
        diagram([
            ["Model", "Parameters", "GPU VRAM Needed", "Use Case"],
            ["Qwen3-4B-Instruct", "4 billion", "~4 GB", "Fast, lightweight, CPU-capable"],
            ["Qwen3-8B-Instruct", "8 billion", "~8 GB", "Balanced performance"],
            ["Qwen3-14B-Instruct", "14 billion", "~16 GB", "High quality, GPU required"],
        ], col_widths=[5*cm, 3*cm, 3.5*cm, 5*cm]),
        caption("Figure 12.1 — Qwen3 model variants"),
        sp(),
        h2("12.3 GPU Detection and Device Selection"),
        code(
"""@staticmethod
def _detect_device() -> str:
    raw = config.QWEN_DEVICE.lower()
    if raw != "auto":
        return raw   # trust explicit config

    if torch.cuda.is_available():        # NVIDIA GPU
        return "cuda"
    if torch.backends.mps.is_available():  # Apple Silicon
        return "mps"
    return "cpu"                           # fallback (slow for large models)"""),
        sp(),
        h2("12.4 Quantization — Making Large Models Fit"),
        p("A 14B parameter model in full float32 precision requires ~56 GB of VRAM. "
          "With <b>4-bit quantization</b> (NF4), the same model fits in ~8 GB. "
          "Quantization reduces the precision of weights, slightly reducing quality "
          "but making the model usable on consumer GPUs."),
        code(
"""# 4-bit quantization config (requires CUDA + bitsandbytes library):
BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",         # NormalFloat4 — best quality 4-bit
    bnb_4bit_compute_dtype=torch.float16,   # compute in FP16 for speed
    bnb_4bit_use_double_quant=True,    # quantise the scale factors too
)

# Enable via .env:
QWEN_QUANTIZATION=4bit
# or
QWEN_QUANTIZATION=8bit"""),
        sp(),
        h2("12.5 The Inference Pipeline"),
        code(
"""# Qwen uses a chat template to format the conversation:
text = tokenizer.apply_chat_template(
    [{"role": "user", "content": prompt}],
    tokenize=False,
    add_generation_prompt=True,   # adds the "assistant:" marker
)

# Tokenise and send to GPU:
inputs = tokenizer([text], return_tensors="pt")
inputs = {k: v.to("cuda") for k, v in inputs.items()}

# Generate:
with torch.no_grad():
    output_ids = model.generate(**inputs,
        max_new_tokens=2048,
        temperature=0.7,
        do_sample=True,
    )

# Decode only the NEW tokens (not the prompt):
generated_ids = output_ids[0][prompt_token_count:]
answer = tokenizer.decode(generated_ids, skip_special_tokens=True)"""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 13 — Retrieval Pipeline Walkthrough
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 13: Retrieval Pipeline Walkthrough")
    story += [
        h2("13.1 Walking Through a Real Question"),
        p('Let\'s follow one question — <i>"What are the available Dubai trips?"</i> — '
          "through every step of the system. This is the most important chapter for "
          "understanding how all the pieces fit together."),
        sp(),
        h2("13.2 Step 1: Query Embedding"),
        code(
"""# HybridRetriever.retrieve_documents() is called with:
query = "What are the available Dubai trips?"

# Step 1: embed the query
q_vec = self.embedding_model.embed_query(query)
# q_vec.shape → (1024,)  — a 1024-dimensional float32 vector
# This vector encodes the semantic meaning of the question"""),
        sp(),
        h2("13.3 Step 2: Dense Retrieval"),
        code(
"""# Step 2: find the 5 most similar chunk vectors in ChromaDB
dense_results = self.vector_store.query(q_vec, top_k=5)

# Returns something like:
[
  {"text": "Dubai packages: Winter Sun 5 nights...", "score": 0.923, "page": 23},
  {"text": "Horizon Tours Dubai itineraries for December...", "score": 0.891, ...},
  {"text": "Luxury hotel options in UAE...", "score": 0.854, ...},
  ...
]"""),
        sp(),
        h2("13.4 Step 3: BM25 Sparse Retrieval"),
        code(
"""# Step 3: keyword-based BM25 search (if corpus is loaded)
# BM25 tokenises the query and scores every chunk by keyword frequency
scores = self._bm25.get_scores(["what", "are", "the", "available", "dubai", "trips"])

# BM25 finds chunks containing the exact words "dubai" and "trips"
# Dense retrieval finds semantically similar chunks even without exact keywords
# These two methods complement each other!"""),
        sp(),
        h2("13.5 Step 4: Reciprocal Rank Fusion"),
        p("RRF merges the two ranked lists. For each chunk, it computes a combined score "
          "based on its rank in each list. A chunk appearing high in both lists gets "
          "a very high combined score."),
        code(
"""# RRF formula: score = Σ weight_i / (k + rank_i)
# k=60 is a smoothing constant
# weight for dense: 0.7, weight for BM25: 0.3

# Example:
# Chunk A: rank 1 in dense, rank 2 in BM25
#   RRF = 0.7/(60+1) + 0.3/(60+2) = 0.01148 + 0.00484 = 0.01632

# Chunk B: rank 3 in dense, rank 1 in BM25
#   RRF = 0.7/(60+3) + 0.3/(60+1) = 0.01111 + 0.00492 = 0.01603

# Chunk A wins the fusion!"""),
        sp(),
        h2("13.6 Step 5: Cross-Encoder Reranking"),
        p("After fusion we have ~5 candidate chunks. The cross-encoder examines each "
          "(query, chunk) pair jointly — not separately — and produces a relevance "
          "score much more accurate than embedding similarity alone."),
        code(
"""# cross-encoder/ms-marco-MiniLM-L-6-v2 processes query+doc together:
pairs = [
    ("What are the available Dubai trips?", "Dubai packages: Winter Sun 5 nights..."),
    ("What are the available Dubai trips?", "Horizon Tours Dubai itineraries..."),
    ("What are the available Dubai trips?", "Luxury hotel options in UAE..."),
]
cross_scores = reranker.predict(pairs)
# [0.9821, 0.9654, 0.7123]  — much more discriminative than cosine similarity

# Top 3 are kept after reranking"""),
        sp(),
        h2("13.7 Step 6: Prompt Construction & Answer Generation"),
        code(
"""# RAGGenerator.build_prompt() assembles:
prompt = '''
You are a professional Tourism AI Assistant...

CONTEXT:
[Source 1: Horizon_Tours_KB.pdf, page 23, relevance=0.98]
Dubai packages: Winter Sun (5 nights, $1,200), Desert Adventure (7 nights,
$1,800), Luxury Escape (4 nights Burj Al Arab, $4,500). All include flights.

[Source 2: Horizon_Tours_KB.pdf, page 24, relevance=0.97]
December 2025 Dubai itineraries include guided desert safaris, dhow cruises,
and Burj Khalifa visits in all packages.

QUESTION: What are the available Dubai trips?
ANSWER:
'''

# GPT-4.1-mini receives this prompt and generates:
answer = '''
Horizon Tours offers three Dubai packages:
1. Winter Sun - 5 nights, $1,200 per person, includes flights from Cairo
2. Desert Adventure - 7 nights, $1,800 per person, with desert safari
3. Luxury Escape - 4 nights at Burj Al Arab, $4,500 per person
All packages are available in December and include guided tours.
(Source: Horizon_Tours_KB.pdf, pages 23-24)
'''
"""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 14 — Function-by-Function
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 14: Function-by-Function Educational Explanation")
    story += [
        h2("14.1 app.py Functions"),

        h3("create_app() → Flask"),
        p("<b>Purpose:</b> Application factory. Creates and fully configures the Flask app."),
        p("<b>Why it exists:</b> Centralises all startup logic. Heavy objects (embedding "
          "model, vector store) are created once here."),
        p("<b>When called:</b> Once at startup when <i>python app.py</i> is run."),
        p("<b>What it does step by step:</b>"),
        b("Creates Flask instance and sets SECRET_KEY and MAX_CONTENT_LENGTH."),
        b("Enables CORS for cross-origin browser clients."),
        b("Instantiates the vector store (Chroma or FAISS based on config)."),
        b("Creates the embedding model, retriever, and RAG generator."),
        b("Calls _seed_knowledge_base() to auto-ingest PDFs from data/."),
        b("Registers the API blueprint."),
        sp(),

        h3("_seed_knowledge_base(app, ingestion, chunker, embedding_model, vector_store, retriever)"),
        p("<b>Purpose:</b> On first startup, automatically ingest all PDFs in data/."),
        p("<b>Why it exists:</b> Without this, users would have to manually POST to "
          "/upload-pdf before the chatbot could answer any questions. With it, the app "
          "is immediately usable after deployment."),
        p("<b>When called:</b> Once inside create_app() at startup."),
        p("<b>Logic:</b> Checks if vector_store.count() > 0. If yes, skips (already seeded). "
          "If no, scans data/*.pdf and ingests each file."),
        sp(),

        h2("14.2 rag/ingestion.py Functions"),

        h3("extract_text(pdf_path) → List[Dict]"),
        p("<b>Input:</b> String path to a PDF file."),
        p("<b>Output:</b> List of page dicts with raw text per page."),
        p("<b>What happens without it:</b> We would have no way to read the PDF's content."),

        h3("clean_text(text) → str"),
        p("<b>Input:</b> Raw extracted text string (may contain \\\\x00 chars, hyphenated words, etc.)"),
        p("<b>Output:</b> Clean, normalised text ready for chunking."),

        h3("process_pdf(pdf_path) → List[Dict]"),
        p("<b>Input:</b> PDF file path."),
        p("<b>Output:</b> List of cleaned page dicts (empty pages dropped)."),
        p("<b>This is the public interface</b> — callers use this, not extract_text directly."),

        h3("process_multiple(pdf_paths) → List[Dict]"),
        p("<b>Purpose:</b> Bulk ingest multiple PDFs with error isolation."),
        p("<b>Why error isolation matters:</b> If one PDF is corrupted, the others still "
          "get ingested. Without try/except per file, one bad PDF would crash the whole batch."),

        h3("get_pdf_metadata(pdf_path) → Dict"),
        p("<b>Purpose:</b> Read document-level metadata (title, author, page count) "
          "without extracting all text."),

        sp(),
        h2("14.3 rag/chunking.py Functions"),

        h3("chunk_text(pages) → List[Dict]"),
        p("<b>Input:</b> List of page dicts from PDFIngestion.process_pdf()."),
        p("<b>Output:</b> List of chunk dicts — the fundamental unit of the RAG system."),
        p("<b>Core logic:</b> For each page, calls RecursiveCharacterTextSplitter.split_text(), "
          "then enriches each chunk with source metadata, char_start, char_end, and IDs."),

        h3("_make_chunk_id(source, page_num, local_idx) → str"),
        p("<b>Purpose:</b> Generate a deterministic 12-character hex ID for each chunk."),
        p("<b>Why deterministic:</b> Enables safe upsert — same chunk always gets same ID."),

        sp(),
        h2("14.4 rag/retrieval.py Functions"),

        h3("_build_bm25(chunks)"),
        p("<b>Purpose:</b> Build an in-memory BM25 index from all corpus chunks."),
        p("<b>When called:</b> After initial seeding and after every new PDF upload."),
        p("<b>What BM25Okapi needs:</b> A tokenised corpus (list of list of words)."),

        h3("retrieve_documents(query, top_k, rerank_top_k, use_reranking)"),
        p("<b>Purpose:</b> The main entry point for retrieval. Orchestrates all steps."),
        p("<b>Input:</b> A natural language query string."),
        p("<b>Output:</b> A ranked list of the most relevant chunk dicts."),

        h3("_bm25_retrieve(query, top_k)"),
        p("<b>Purpose:</b> Keyword-based retrieval using BM25."),
        p("<b>Important detail:</b> Normalises scores by dividing by the max score, "
          "so all BM25 scores are in [0, 1] before fusion."),

        h3("rerank_documents(query, documents, top_k)"),
        p("<b>Purpose:</b> Use the cross-encoder to re-score and re-rank candidates."),
        p("<b>Graceful fallback:</b> If reranker fails to load, returns documents in "
          "original order. Never raises an exception that would break the pipeline."),

        h3("compress_context(query, documents, max_tokens)"),
        p("<b>Purpose:</b> Truncate the context to fit within the token budget."),
        p("<b>Logic:</b> Uses 1 token ≈ 4 characters as an approximation (works for English)."),

        h3("_reciprocal_rank_fusion(result_lists, weights, k)"),
        p("<b>Purpose:</b> Merge multiple ranked lists into one using the RRF algorithm."),
        p("<b>k=60:</b> This constant prevents the highest-ranked documents from "
          "completely dominating. It provides a floor value."),

        sp(),
        h2("14.5 rag/generator.py Functions"),

        h3("RAGGenerator.build_prompt(question, documents)"),
        p("<b>Purpose:</b> Construct the full prompt to send to the LLM."),
        p("<b>What it produces:</b> The TOURISM_SYSTEM_PROMPT template filled with "
          "numbered source blocks and the user's question."),
        p("<b>Token safety:</b> Truncates context if it exceeds MAX_CONTEXT_TOKENS * 4 chars."),

        h3("RAGGenerator.generate_answer(question, documents, model_name)"),
        p("<b>Purpose:</b> Build the prompt, call the LLM, format the response."),
        p("<b>Returns:</b> dict with question, answer, sources, model, usage, retrieved_count."),

        h3("RAGGenerator.answer_without_context(question)"),
        p("<b>Purpose:</b> When no relevant documents are found, return a polite 'not found' "
          "message in the user's language (English or Arabic)."),
        p("<b>Why not call the LLM?</b> Without context, the LLM would hallucinate. It is "
          "better to return a honest 'I don't know' than a made-up answer."),

        h3("_format_sources(documents) → List[Dict]"),
        p("<b>Purpose:</b> De-duplicate sources and build clean citation objects."),

        h3("_detect_language(text) → 'ar' or 'en'"),
        p("<b>Purpose:</b> Detect if the user wrote in Arabic or English."),
        p("<b>How:</b> Counts Arabic Unicode characters (U+0600–U+06FF) vs. ASCII "
          "alphabetic characters. Majority wins."),

        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 15 — Class-by-Class
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 15: Class-by-Class Educational Explanation")
    story += [
        h2("15.1 PDFIngestion"),
        p("<b>Purpose:</b> Encapsulates all PDF reading logic."),
        p("<b>Key design decision:</b> Uses class-level compiled regex patterns "
          "(_CLEAN_PATTERN, _MULTI_NEWLINE, etc.). Compiling regex once at class "
          "definition time is ~10x faster than compiling inside a method call."),
        p("<b>Practical example:</b>"),
        code(
"""ingestion = PDFIngestion()
pages = ingestion.process_pdf("data/Horizon_Tours_KB.pdf")
# pages[0] = {"text": "Chapter 1: Dubai...", "page_number": 1, ...}
# pages[1] = {"text": "Winter Sun package...", "page_number": 2, ...}"""),
        sp(),

        h2("15.2 TextChunker"),
        p("<b>Purpose:</b> Converts page-level text into embedding-ready chunks."),
        p("<b>Constructor parameters:</b>"),
        b("chunk_size: maximum characters per chunk (default 1000 from config)"),
        b("chunk_overlap: shared characters between consecutive chunks (default 200)"),
        p("<b>Internal state:</b> Holds one RecursiveCharacterTextSplitter instance, "
          "created once and reused for all calls — efficient."),
        p("<b>Practical example:</b>"),
        code(
"""chunker = TextChunker(chunk_size=1000, chunk_overlap=200)
chunks = chunker.chunk_text(pages)
print(f"Produced {len(chunks)} chunks from {len(pages)} pages")
# Produced 847 chunks from 124 pages"""),
        sp(),

        h2("15.3 EmbeddingModel"),
        p("<b>Purpose:</b> Unified embedding interface hiding provider differences."),
        p("<b>Attributes:</b> model_name, provider, dimension, _prefixes, _model/_client"),
        p("<b>Key design — lazy provider check:</b> _load() is called in __init__ but "
          "heavy provider-specific imports (sentence_transformers, openai) happen "
          "inside _load(), not at module import time."),
        sp(),

        h2("15.4 HybridRetriever"),
        p("<b>Purpose:</b> Orchestrates the full retrieval pipeline."),
        p("<b>Hybrid</b> = BM25 (sparse) + dense vector search, fused via RRF."),
        p("<b>State:</b> Holds references to vector_store, embedding_model, and "
          "the BM25 index (_bm25, _corpus_chunks, _corpus_texts)."),
        p("<b>Why hybrid?</b> Dense retrieval excels at semantic similarity but can miss "
          "exact keyword matches. BM25 excels at exact keyword matching but cannot "
          "understand paraphrases. Together they cover each other's blind spots."),
        sp(),

        h2("15.5 ModelRegistry"),
        p("<b>Purpose:</b> Thread-safe singleton that manages loaded LLM instances."),
        p("<b>Singleton pattern:</b> __new__ ensures only one instance ever exists, "
          "using a class-level lock for thread safety."),
        p("<b>Lazy loading:</b> Models are not loaded until first request. The 14B Qwen "
          "model takes 30+ seconds to load. Only load it when someone actually requests it."),
        p("<b>Runtime switching:</b> switch_model() changes the active model and loads "
          "it if not already cached. Old models stay in memory (GPU VRAM allows)."),
        code(
"""# ModelRegistry is a singleton — same instance everywhere:
from rag.generator import registry

registry.switch_model("Qwen/Qwen3-8B-Instruct")
# Logs: "Model switched: gpt-4.1-mini → Qwen/Qwen3-8B-Instruct"

# Later requests automatically use the new model
model = registry.get_model()  # returns QwenModel instance"""),
        sp(),

        h2("15.6 RAGGenerator"),
        p("<b>Purpose:</b> Connects retrieval output to LLM input/output."),
        p("<b>Stateless design:</b> RAGGenerator holds no state beyond a reference to "
          "the ModelRegistry. Every call is independent."),
        sp(),

        h2("15.7 OpenAIModel"),
        p("<b>Purpose:</b> Production-grade OpenAI API wrapper with retry logic."),
        p("<b>Key feature — tenacity retry:</b> Automatically handles rate limit errors "
          "with exponential backoff. Without this, a burst of requests that hits "
          "OpenAI's rate limit would crash the app."),
        sp(),

        h2("15.8 QwenModel"),
        p("<b>Purpose:</b> Run Qwen LLMs locally using Hugging Face Transformers."),
        p("<b>Key feature — deferred imports:</b> torch and transformers are imported "
          "inside _load(), not at module level. This means the app can start and serve "
          "OpenAI requests even on a machine without PyTorch installed."),
        sp(),

        h2("15.9 ChromaStore"),
        p("<b>Purpose:</b> Persistent vector database using ChromaDB."),
        p("<b>Persistence:</b> PersistentClient writes to vectorstore_data/chroma_db/ "
          "automatically. Data survives app restarts."),

        h2("15.10 FAISSStore"),
        p("<b>Purpose:</b> Fast exact-search vector store using FAISS."),
        p("<b>Manual persistence:</b> save() must be called explicitly after add_documents(). "
          "The code calls it immediately — if the process crashes mid-ingest, the last "
          "batch might not be persisted. This is a known trade-off vs. ChromaDB."),

        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 16 — API Development
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 16: API Development — Routes & Schemas")
    story += [
        h2("16.1 REST API Design Principles"),
        p("A REST API uses HTTP methods to express intent:"),
        diagram([
            ["Method", "Meaning", "Used For"],
            ["GET", "Read — fetch data, no side effects", "/health, /models, /sources"],
            ["POST", "Create / trigger action", "/chat, /upload-pdf, /switch-model"],
            ["PUT", "Full replace of a resource", "Not used in this project"],
            ["DELETE", "Remove a resource", "Not used in this project"],
        ], col_widths=[3*cm, 6.5*cm, 6.5*cm]),
        sp(),

        h2("16.2 GET /health"),
        p("<b>Purpose:</b> Liveness probe. Load balancers, Docker, and Kubernetes call "
          "this endpoint to check if the service is running."),
        p("<b>Response example:</b>"),
        code(
"""GET /health
→ 200 OK
{
  "status": "ok",
  "version": "1.0.0",
  "active_model": "gpt-4.1-mini",
  "active_embedding": "BAAI/bge-large-en-v1.5",
  "vector_store_backend": "chroma",
  "document_count": 847,
  "gpu_info": {"cuda": false, "mps": false, "device": "cpu"}
}"""),
        sp(),

        h2("16.3 POST /chat"),
        p("<b>Purpose:</b> The main RAG endpoint. Accepts a question, runs retrieval "
          "and generation, returns a cited answer."),
        code(
"""# Request:
POST /chat
Content-Type: application/json

{
  "question": "What are the available Dubai trips?",
  "model": "gpt-4.1-mini",  // optional — overrides active model
  "top_k": 5,               // optional — override default retrieval count
  "rerank_top_k": 3,        // optional — override reranking count
  "use_reranking": true     // optional — enable/disable cross-encoder
}

# Response:
{
  "question": "What are the available Dubai trips?",
  "answer": "Horizon Tours offers three Dubai packages: Winter Sun...",
  "sources": [
    {"source": "Horizon_Tours_KB.pdf", "page_number": 23, "score": 0.9821,
     "excerpt": "Dubai packages: Winter Sun (5 nights, $1,200)..."},
  ],
  "model": "gpt-4.1-mini",
  "retrieved_count": 3,
  "usage": {"prompt_tokens": 892, "completion_tokens": 187, "total_tokens": 1079},
  "latency_s": 1.342
}"""),
        sp(),

        h2("16.4 POST /upload-pdf"),
        p("<b>Purpose:</b> Add a new PDF to the knowledge base at runtime."),
        code(
"""# Request (multipart form):
POST /upload-pdf
Content-Type: multipart/form-data

file: <binary PDF content>

# Response (201 Created):
{
  "filename": "new_destinations_2026.pdf",
  "pages_processed": 47,
  "chunks_created": 312,
  "message": "Successfully ingested new_destinations_2026.pdf"
}

# Errors:
# 400 — no file in request, empty filename, non-PDF file
# 422 — PDF has no extractable text (scanned image PDF)
# 503 — if knowledge base is empty when /chat is called"""),
        sp(),

        h2("16.5 GET /models"),
        p("<b>Purpose:</b> Discover available models and their status."),
        code(
"""GET /models
→ {
  "active_model": "gpt-4.1-mini",
  "models": [
    {"name": "gpt-4.1-mini", "provider": "openai", "loaded": true,
     "active": true, "max_tokens": 4096, "context_window": 1047576},
    {"name": "Qwen/Qwen3-8B-Instruct", "provider": "qwen",
     "loaded": false, "active": false, ...},
    ...
  ],
  "embedding_models": ["BAAI/bge-large-en-v1.5", ...],
  "active_embedding": "BAAI/bge-large-en-v1.5"
}"""),
        sp(),

        h2("16.6 POST /switch-model"),
        p("<b>Purpose:</b> Change the active LLM at runtime without restarting the app."),
        code(
"""POST /switch-model
{"model": "Qwen/Qwen3-8B-Instruct"}

→ 200 OK
{
  "previous_model": "gpt-4.1-mini",
  "current_model": "Qwen/Qwen3-8B-Instruct",
  "message": "Active model switched to 'Qwen/Qwen3-8B-Instruct'"
}

# Note: this triggers model download on first call (~8 GB for Qwen3-8B)
# Subsequent switches back to this model are instant (cached in memory)"""),
        sp(),

        h2("16.7 Error Handling Pattern"),
        p("All routes use the _json_error() helper for consistent error responses. "
          "Every error includes a human-readable message and optional detail string."),
        code(
"""def _json_error(message: str, detail: str = None, status: int = 400):
    body = {"error": message}
    if detail:
        body["detail"] = detail
    return jsonify(body), status

# Usage:
return _json_error("Only PDF files are accepted.", status=400)
# → {"error": "Only PDF files are accepted."}, 400"""),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 17 — Complete Request Lifecycle
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 17: Complete Request Lifecycle")
    story += [
        h2("17.1 From HTTP Request to JSON Response"),
        p("This chapter traces the complete lifecycle of a single POST /chat request, "
          "showing exactly what happens in each file and function."),
        sp(),
        flow_diagram([
            "1. Client sends: POST /chat  {\"question\": \"What Dubai trips exist?\"}",
            "2. Flask receives the HTTP request and routes to chat() in api/routes.py",
            "3. ChatRequest.model_validate() validates JSON — ensures question ≥ 1 char",
            "4. vector_store.count() check — returns 503 if knowledge base is empty",
            "5. retriever.retrieve_documents(query) called",
            "6.   └─ embedding_model.embed_query()  →  1024-dim query vector",
            "7.   └─ vector_store.query(q_vec, top_k=5)  →  5 dense results",
            "8.   └─ bm25.get_scores(query_tokens)  →  5 BM25 results",
            "9.   └─ _reciprocal_rank_fusion([dense, bm25])  →  merged list",
            "10.  └─ reranker.predict([(query, chunk1), ...])  →  reranked top-3",
            "11. rag_generator.generate_answer(question, docs) called",
            "12.  └─ build_prompt(question, docs)  →  context-injected prompt string",
            "13.  └─ registry.get_model()  →  OpenAIModel instance",
            "14.  └─ model.generate(prompt)  →  calls OpenAI API",
            "15.  └─ _format_sources(docs)  →  clean citation list",
            "16. jsonify(result)  →  JSON serialisation",
            "17. Flask sends HTTP 200 with JSON body — latency logged",
        ], "Complete POST /chat Lifecycle"),
        sp(),
        h2("17.2 Startup Sequence"),
        flow_diagram([
            "python app.py",
            "load_dotenv() — reads .env file into environment",
            "config.py evaluated — all settings loaded from env vars",
            "create_app() called",
            "get_embedding_model() — downloads/loads BGE model (~30s first time)",
            "ChromaStore() or FAISSStore() — opens/creates vector index",
            "HybridRetriever() — initialised with store + embedding model",
            "RAGGenerator() + ModelRegistry() — singleton created",
            "_seed_knowledge_base() — ingests PDFs in data/ if vector store empty",
            "app.register_blueprint(api_bp) — routes activated",
            "flask_app.run(host=0.0.0.0, port=5000) — server starts listening",
        ], "Application Startup Sequence"),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 18 — Common Mistakes & Debugging
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 18: Common Mistakes & Debugging")
    story += [
        h2("18.1 Flask Errors"),
        diagram([
            ["Error", "Cause", "Solution"],
            ["500 on first request", "Embedding model not loaded", "Check logs for import errors, verify requirements.txt"],
            ["503 Knowledge base empty", "_seed failed silently", "Check data/ has PDFs; view logs for seed errors"],
            ["400 Invalid request", "Missing 'question' field", "POST with Content-Type: application/json"],
            ["422 Validation error", "question is empty string", "Strip whitespace before sending"],
            ["CORS error in browser", "CORS not configured", "flask-cors is installed; check CORS(app) in create_app"],
        ], col_widths=[4*cm, 5.5*cm, 7*cm]),
        sp(),

        h2("18.2 Embedding & Vector Store Errors"),
        code(
"""# Problem: "dimension mismatch" when querying FAISS
# Cause: You changed DEFAULT_EMBEDDING_MODEL but the saved FAISS index
#        was built with a different model (different vector dimensions).
# Solution: Delete vectorstore_data/faiss_db/ and re-ingest.

# Problem: ChromaDB "Collection not found" error
# Solution: Run reset() or delete vectorstore_data/chroma_db/ to rebuild.

# Problem: Embedding model download fails
# Solution: Check internet connection. Models download from HuggingFace Hub.
# Set HF_HOME=/path/to/cache to control download location."""),
        sp(),

        h2("18.3 OpenAI API Errors"),
        code(
"""# AuthenticationError: OPENAI_API_KEY is not set or invalid
# → Add OPENAI_API_KEY=sk-... to .env file

# RateLimitError: Too many requests per minute
# → tenacity will auto-retry up to 4 times with exponential backoff
# → If persistent, upgrade OpenAI plan tier

# InvalidRequestError: "maximum context length exceeded"
# → Reduce MAX_CONTEXT_TOKENS or TOP_K in config/env
# → Use gpt-4.1-mini or gpt-4.1 which have 1M+ context windows"""),
        sp(),

        h2("18.4 Qwen / GPU Errors"),
        code(
"""# CUDA out of memory when loading Qwen3-14B
# → Enable quantization: QWEN_QUANTIZATION=4bit
# → Or use a smaller model: Qwen/Qwen3-4B-Instruct

# RuntimeError: Expected all tensors to be on the same device
# → Do not mix .to("cuda") and .to("cpu") in inference
# → QwenModel handles device placement automatically

# bitsandbytes not found when using 4-bit quantization
# → pip install bitsandbytes (requires CUDA driver 11.0+)
# → Uncomment bitsandbytes in requirements.txt

# Slow inference on CPU
# → Expected: 4B model ~2-5 tokens/sec on CPU
# → Use GPU or switch to OpenAI for production"""),
        sp(),

        h2("18.5 Debugging Tips"),
        b("Set LOG_LEVEL=DEBUG in .env for verbose output from all components."),
        b("Call GET /health to verify what model and embedding are active."),
        b("Call GET /sources to see which PDFs are in the knowledge base."),
        b("Use GET /models to check which models are loaded vs. just registered."),
        b("Test retrieval independently by calling retriever.retrieve_documents() in a Python shell before testing the full API."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 19 — Performance Optimisation
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 19: Performance Optimisation")
    story += [
        h2("19.1 Embedding Model Caching"),
        p("The get_embedding_model() singleton cache means the embedding model loads "
          "once per process. This is already implemented. In a multi-worker deployment "
          "(Gunicorn with 4 workers), each worker loads its own copy — consider a "
          "shared embedding service for large-scale deployments."),
        sp(),

        h2("19.2 Chunk Tuning for Tourism Data"),
        diagram([
            ["Parameter", "Default", "Try For Tourism Data", "Effect"],
            ["CHUNK_SIZE", "1000", "800–1200", "Smaller = more precise, more chunks"],
            ["CHUNK_OVERLAP", "200", "150–250", "More overlap = fewer missed boundary facts"],
            ["TOP_K", "5", "7–10", "More candidates = better recall, slower"],
            ["RERANK_TOP_K", "3", "3–5", "More reranked = better precision"],
            ["SIMILARITY_THRESHOLD", "0.3", "0.4–0.5", "Higher = fewer but more relevant results"],
        ], col_widths=[4.5*cm, 2.5*cm, 4*cm, 6*cm]),
        sp(),

        h2("19.3 Retrieval Tuning"),
        p("The BM25/dense weights (BM25_WEIGHT=0.3, DENSE_WEIGHT=0.7) favour semantic "
          "search. For tourism queries that often contain specific keywords (hotel names, "
          "city names, prices), you might increase BM25_WEIGHT to 0.4–0.5."),
        sp(),

        h2("19.4 GPU Optimisation for Qwen"),
        code(
"""# For production Qwen deployment with NVIDIA GPU:

# 1. Use 4-bit quantization to maximise throughput:
QWEN_QUANTIZATION=4bit

# 2. Use torch.compile() for ~20% speedup (PyTorch 2.0+):
model = torch.compile(model)

# 3. For concurrent requests, use batched inference or
#    run Qwen behind vLLM (a high-throughput serving engine):
# pip install vllm
# python -m vllm.entrypoints.openai.api_server \\
#   --model Qwen/Qwen3-8B-Instruct --port 8000"""),
        sp(),

        h2("19.5 Vector Store Scaling"),
        p("For very large knowledge bases (>1M chunks), consider:"),
        b("Switch from IndexFlatIP to IndexIVFPQ in FAISS — approximate but ~100x faster."),
        b("Use ChromaDB's HNSW index (already enabled) — automatically scales well."),
        b("For enterprise scale (billions of vectors), consider Pinecone, Weaviate, or Qdrant."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 20 — Production Deployment
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 20: Production Deployment — Docker")
    story += [
        h2("20.1 Why Docker?"),
        p("Docker packages your application and all its dependencies into a "
          "<b>container</b> — a portable, isolated environment. 'It works on my machine' "
          "becomes 'it works everywhere the Docker daemon runs.'"),
        p("For the Tourism RAG system, this is critical: PyMuPDF requires C libraries, "
          "PyTorch requires specific CUDA versions, and ChromaDB requires SQLite. "
          "Docker ensures all these dependencies are bundled correctly."),
        sp(),

        h2("20.2 The Dockerfile — Three Stages"),
        p("This project uses a <b>multi-stage build</b> with three stages:"),
        code(
"""# Stage 1: base — base OS with system dependencies
FROM python:3.12-slim AS base
RUN apt-get install -y build-essential libgomp1 curl
WORKDIR /app

# Stage 2: deps — install Python packages into a virtualenv
FROM base AS deps
COPY requirements.txt .
RUN python -m venv /opt/venv
RUN pip install -r requirements.txt  # cached layer — only rebuilds if requirements.txt changes

# Stage 3: app — final image with source code
FROM base AS app
COPY --from=deps /opt/venv /opt/venv  # copy pre-built venv
COPY . .                               # copy source code
RUN useradd -m -u 1000 tourism        # run as non-root for security
USER tourism
EXPOSE 5000
CMD ["python", "app.py"]"""),
        p("<b>Why three stages?</b> The deps stage caches the expensive pip install. "
          "If you change only source code (not requirements.txt), Docker reuses the "
          "cached deps layer — rebuild takes seconds not minutes."),
        sp(),

        h2("20.3 Docker Compose"),
        p("docker-compose.yml orchestrates the service and its volumes:"),
        code(
"""# Start the full system:
docker compose up --build

# Start in background:
docker compose up -d

# View logs:
docker compose logs -f tourism-rag

# Stop:
docker compose down"""),
        sp(),

        h2("20.4 Environment Variables in Production"),
        code(
"""# Copy the example file and fill in real values:
cp .env.example .env

# Required:
OPENAI_API_KEY=sk-...your-key...

# Recommended changes for production:
DEBUG=False
SECRET_KEY=long-random-string-here
LOG_LEVEL=WARNING
VECTOR_STORE_BACKEND=chroma   # chroma for prod, faiss for research

# For Qwen on GPU:
QWEN_DEVICE=cuda
QWEN_QUANTIZATION=4bit
DEFAULT_LLM_MODEL=Qwen/Qwen3-8B-Instruct"""),
        sp(),

        h2("20.5 Health Check and Volumes"),
        p("The Dockerfile and docker-compose.yml both define a health check that calls "
          "GET /health every 30 seconds. Docker will mark the container as unhealthy "
          "and restart it if health checks fail 3 times in a row."),
        p("Three named volumes ensure data survives container restarts:"),
        b("tourism-data — PDFs uploaded via /upload-pdf"),
        b("tourism-vectorstore — ChromaDB and FAISS index files"),
        b("tourism-model-cache — downloaded HuggingFace model weights"),
        note("Without named volumes, vector store data and downloaded models would be "
             "lost every time the container restarts, requiring full re-ingestion and "
             "re-download — which could take 30+ minutes."),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 21 — Advanced Improvements
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 21: Advanced Improvements")
    story += [
        h2("21.1 Hybrid Search Enhancement"),
        p("The current hybrid retrieval uses equal-weight BM25 + dense fusion. "
          "A more advanced approach uses <b>learned fusion weights</b> trained on "
          "queries with ground-truth relevance labels. The weights are optimised "
          "per query type."),
        sp(),

        h2("21.2 Advanced Reranking"),
        p("The current cross-encoder (ms-marco-MiniLM-L-6-v2) is fast but moderate "
          "quality. Improvements:"),
        b("BGE-Reranker-Large — higher quality cross-encoder from BAAI"),
        b("Cohere Rerank API — cloud-based reranking service, excellent quality"),
        b("RankGPT — use GPT-4 itself to rerank by asking it to order documents"),
        sp(),

        h2("21.3 Multi-Agent Systems"),
        p("For complex queries, a single retrieval step may not be enough. "
          "A <b>multi-agent RAG system</b> could use:"),
        b("Query decomposition agent: splits 'What Dubai trips exist and are they "
          "halal-friendly?' into two sub-queries"),
        b("Retrieval agent per sub-query"),
        b("Synthesis agent: merges the two answers into one coherent response"),
        sp(),

        h2("21.4 Graph RAG"),
        p("Instead of treating documents as flat chunks, <b>Graph RAG</b> builds a "
          "knowledge graph where entities (hotels, destinations, prices) are nodes "
          "and relationships (located_in, costs, includes) are edges. Retrieval "
          "then traverses the graph — finding not just similar text, but "
          "logically connected facts."),
        p("Example: Query 'luxury Dubai hotels under $500/night' would traverse: "
          "Dubai → has_hotels → Hotel A, Hotel B → has_price → $450, $380"),
        sp(),

        h2("21.5 Real-Time Tourism Data"),
        p("The current system is static — knowledge comes only from ingested PDFs. "
          "For real-time availability and pricing, add:"),
        b("Tool-use / function calling: the LLM can call a flights API or hotels API "
          "when it detects a pricing query."),
        b("Web search tool: for up-to-date visa requirements or travel advisories."),
        b("Scheduled re-ingestion: automatically re-ingest updated PDFs weekly."),
        sp(),

        h2("21.6 Streaming Responses"),
        p("The current /chat endpoint waits for the full answer before responding. "
          "For better user experience, implement Server-Sent Events (SSE) streaming:"),
        code(
"""@bp.route("/chat/stream", methods=["POST"])
def chat_stream():
    def generate():
        for chunk in model.generate(prompt, stream=True):
            yield f"data: {json.dumps({'token': chunk})}\\n\\n"
        yield "data: [DONE]\\n\\n"
    return Response(generate(), mimetype="text/event-stream")"""),
        sp(),

        h2("21.7 Multilingual Expansion"),
        p("The current system detects Arabic vs. English. To expand to all languages:"),
        b("Replace the Unicode heuristic with langdetect library"),
        b("Use multilingual-e5-large embedding (already in the registry!) for cross-lingual retrieval"),
        b("Translate the system prompt to the detected language"),
        PageBreak(),
    ]

    # ══════════════════════════════════════════════════════════════════════════
    # CHAPTER 22 — Final Review
    # ══════════════════════════════════════════════════════════════════════════
    story += ch("Chapter 22: Final Project Review")
    story += [
        h2("22.1 What You Have Learned"),
        p("You have studied a complete, production-grade RAG system from first principles. "
          "Let us summarise every concept covered:"),
        sp(),
        diagram([
            ["Concept", "Where Learned", "Key Takeaway"],
            ["RAG", "Ch. 1, 5", "LLM + retrieved context = grounded, cited answers"],
            ["Flask", "Ch. 4", "Lightweight web framework; app factory + blueprints"],
            ["PDF Extraction", "Ch. 6", "PyMuPDF extracts; regex cleans; page dicts persist metadata"],
            ["Chunking", "Ch. 7", "Overlap prevents boundary splits; 1000 chars is good default"],
            ["Embeddings", "Ch. 8", "Vectors encode meaning; cosine similarity finds similar"],
            ["ChromaDB", "Ch. 9", "Persistent vector DB with automatic HNSW indexing"],
            ["FAISS", "Ch. 9", "Fast exact search; manual persistence; IP index on L2-normed vectors"],
            ["LangChain", "Ch. 10", "RecursiveCharacterTextSplitter with separator hierarchy"],
            ["OpenAI", "Ch. 11", "Chat completions API with tenacity retry"],
            ["Qwen", "Ch. 12", "Local LLM inference with 4-bit quantization on GPU"],
            ["Hybrid Retrieval", "Ch. 13", "BM25 + dense + RRF + cross-encoder = best of all worlds"],
            ["API Design", "Ch. 16", "REST endpoints; Pydantic validation; consistent errors"],
            ["Docker", "Ch. 20", "Multi-stage build; named volumes; health checks"],
        ], col_widths=[4*cm, 3.5*cm, 9*cm]),
        sp(),

        h2("22.2 The Complete Data Flow"),
        flow_diagram([
            "PDF uploaded → PDFIngestion extracts + cleans text per page",
            "TextChunker splits pages into 1000-char overlapping chunks",
            "EmbeddingModel converts chunk texts to 1024-dim float32 vectors",
            "ChromaStore/FAISSStore persists vectors + metadata to disk",
            "─── QUERY TIME ───",
            "User POSTs question to Flask /chat endpoint",
            "ChatRequest validates the JSON; 503 if DB empty",
            "EmbeddingModel.embed_query() converts question to vector",
            "Dense search: ChromaDB finds top-5 semantically similar chunks",
            "Sparse search: BM25 finds top-5 keyword-matching chunks",
            "RRF fuses both lists into one ranked list",
            "CrossEncoder reranks to final top-3 most relevant chunks",
            "RAGGenerator.build_prompt() injects chunks into system prompt",
            "OpenAI/Qwen generates a grounded, cited answer",
            "Flask returns JSON: answer + sources + latency + token usage",
        ], "End-to-End System Flow"),
        sp(),

        h2("22.3 How to Rebuild This Project from Scratch"),
        p("With this guide, you have everything needed to rebuild the system:"),
        b("Phase 1 — Setup: Create folder structure, config.py, requirements.txt, .env"),
        b("Phase 2 — Ingestion: Implement PDFIngestion and TextChunker"),
        b("Phase 3 — Vector Store: Implement ChromaStore and FAISSStore"),
        b("Phase 4 — Embeddings: Implement EmbeddingModel with OpenAI and HF backends"),
        b("Phase 5 — Retrieval: Implement HybridRetriever with BM25, RRF, reranking"),
        b("Phase 6 — Generation: Implement ModelRegistry, RAGGenerator, build_prompt()"),
        b("Phase 7 — Models: Implement OpenAIModel with retry; QwenModel with quantization"),
        b("Phase 8 — API: Implement Flask routes, Pydantic schemas, app factory"),
        b("Phase 9 — Evaluation: Implement faithfulness, precision, recall metrics"),
        b("Phase 10 — Deployment: Write Dockerfile and docker-compose.yml"),
        sp(),

        h2("22.4 Closing Words"),
        p("You have studied a system that demonstrates almost every core concept in "
          "modern AI engineering: vector search, hybrid retrieval, cross-encoder "
          "reranking, local and cloud LLMs, quantization, REST API design, Pydantic "
          "validation, Docker deployment, and evaluation metrics."),
        p("The most important insight from this project: <b>RAG is fundamentally about "
          "information retrieval, not just language modelling</b>. The quality of your "
          "retrieval pipeline — chunk size, embedding choice, hybrid search, reranking — "
          "determines the quality of your answers far more than the choice of LLM."),
        p("The Tourism AI Assistant is production-ready. It handles real multilingual "
          "queries, cites its sources, refuses to hallucinate, supports runtime model "
          "switching, deploys with Docker, and evaluates its own answer quality. "
          "This is the foundation of every enterprise RAG system built today."),
        sp(2),
        HRFlowable(width="60%", thickness=2, color=C_ACCENT, spaceAfter=16),
        Paragraph("End of Guide", S("EG",
            fontSize=13, fontName="Helvetica-BoldOblique",
            textColor=C_GRAY, alignment=TA_CENTER)),
    ]

    return story


# ── Build PDF ─────────────────────────────────────────────────────────────────

def main():
    from reportlab.platypus import SimpleDocTemplate
    doc = SimpleDocTemplate(
        OUTPUT,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2.5*cm,
        bottomMargin=2.5*cm,
        title="Tourism RAG System — Complete Educational Guide",
        author="AI Engineering Course",
        subject="RAG System Educational Guide",
    )
    story = build_story()
    doc.build(story)
    print(f"[OK] PDF generated: {OUTPUT}")

if __name__ == "__main__":
    main()
