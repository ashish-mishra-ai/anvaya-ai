# Stage 1: Build frontend
FROM node:20-alpine AS frontend
WORKDIR /app/web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Stage 2: Python app
FROM python:3.12-slim AS runtime

WORKDIR /app

COPY pyproject.toml ./
COPY src/ ./src/

RUN pip install --no-cache-dir .

COPY config.yaml.example ./config.yaml
COPY --from=frontend /app/web/dist ./web/dist

RUN mkdir -p /app/data/models

EXPOSE 8080

ENV ANVAYA_CONFIG=/app/config.yaml

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8080"]
