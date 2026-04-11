# ============================================================
# Anvaya — Lightweight production image
# For use with external Ollama or any LLM provider
# ============================================================

# Stage 1: Build frontend
FROM node:20-alpine AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci --ignore-scripts
COPY web/ ./
RUN npm run build

# Stage 2: Build Python deps (include faster-whisper for local STT — no extra pip in the image)
FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src/ ./src/
RUN pip install --no-cache-dir --prefix=/install '.[meeting]'

# Stage 3: Runtime
FROM python:3.12-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r anvaya && useradd -r -g anvaya -d /app -s /bin/false anvaya

WORKDIR /app

COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY config.yaml.example ./config.yaml
COPY --from=frontend /app/web/dist ./web/dist

RUN mkdir -p /app/data/models && chown -R anvaya:anvaya /app

VOLUME ["/app/data"]

# Hugging Face / CTranslate2 caches on the mounted volume (works with read-only root in compose)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANVAYA_CONFIG=/app/config.yaml \
    HF_HOME=/app/data/cache/huggingface \
    XDG_CACHE_HOME=/app/data/cache

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8080/health').raise_for_status()" || exit 1

EXPOSE 8080

USER anvaya

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
