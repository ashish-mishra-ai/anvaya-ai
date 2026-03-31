# ============================================================
# Anvaya — Multi-stage, hardened Docker build
# ============================================================

# Stage 1: Build frontend
FROM node:20-alpine@sha256:b14cfe2a1d3f23ecaad1a2acf3b479be6a1673a27fbb3d42cf6e4ba484c4226e AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci --ignore-scripts
COPY web/ ./
RUN npm run build

# Stage 2: Build Python deps
FROM python:3.12-slim@sha256:4efa69bf17cfbd2baa8f5e4c157c2d3d3fd20e67949a23e14b0edb7110460178 AS builder
WORKDIR /build
COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir --prefix=/install .

# Stage 3: Runtime (minimal image)
FROM python:3.12-slim@sha256:4efa69bf17cfbd2baa8f5e4c157c2d3d3fd20e67949a23e14b0edb7110460178 AS runtime

# Security: non-root user
RUN groupadd -r anvaya && useradd -r -g anvaya -d /app -s /bin/false anvaya

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY src/ ./src/
COPY config.yaml.example ./config.yaml
COPY --from=frontend /app/web/dist ./web/dist

# Create data directory with correct permissions
RUN mkdir -p /app/data/models && chown -R anvaya:anvaya /app

# Security: read-only filesystem hints
# (actual enforcement done via docker run --read-only)
VOLUME ["/app/data"]

# Security headers
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ANVAYA_CONFIG=/app/config.yaml

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8080/health').raise_for_status()" || exit 1

EXPOSE 8080

# Run as non-root
USER anvaya

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
