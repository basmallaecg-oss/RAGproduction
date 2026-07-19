# ─── Stage 1: base ───────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

# System dependencies for PyMuPDF and native libs
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libgomp1 \
        curl \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ─── Stage 2: dependencies ───────────────────────────────────────────────────
FROM base AS deps

COPY requirements.txt .

# Install Python deps in a virtualenv for clean layering
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ─── Stage 3: app ─────────────────────────────────────────────────────────────
FROM base AS app

ENV PATH="/opt/venv/bin:$PATH"
COPY --from=deps /opt/venv /opt/venv

WORKDIR /app

# Copy source code
COPY . .

# Create directories that the app expects
RUN mkdir -p data vectorstore_data/chroma_db vectorstore_data/faiss_db reports

# Non-root user for security
RUN useradd -m -u 1000 tourism && chown -R tourism:tourism /app
USER tourism

# Expose Flask port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Default: start the Flask app
CMD ["python", "app.py"]
