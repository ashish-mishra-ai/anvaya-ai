# ============================================================
# Anvaya — Lightweight production image
# For use with external Ollama or any LLM provider
# ============================================================

# Stage 1: Build frontend
FROM node:20-alpine@sha256:f598378b5240225e6beab68fa9f356db1fb8efe55173e6d4d8153113bb8f333c AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci --ignore-scripts
COPY web/ ./
RUN npm run build

# Stage 2: Build Python deps
FROM python:3.12-slim@sha256:804ddf3251a60bbf9c92e73b7566c40428d54d0e79d3428194edf40da6521286 AS builder
WORKDIR /build
COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir --prefix=/install .

# Stage 3: Runtime
FROM python:3.12-slim@sha256:804ddf3251a60bbf9c92e73b7566c40428d54d0e79d3428194edf40da6521286 AS runtime

RUN groupadd -r anvaya && useradd -r -g anvaya -d /app -s /bin/false anvaya

WORKDIR /app

COPY --from=builder /install /usr/local
COPY src/ ./src/
COPY config.yaml.example ./config.yaml
COPY --from=frontend /app/web/dist ./web/dist

RUN mkdir -p /app/data/models && chown -R anvaya:anvaya /app

VOLUME ["/app/data"]

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANVAYA_CONFIG=/app/config.yaml

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8080/health').raise_for_status()" || exit 1

EXPOSE 8080

USER anvaya

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
