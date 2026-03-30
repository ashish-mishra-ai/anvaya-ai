# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-03-30

### Added
- Note CRUD with markdown editor (6 note types: note, meeting, daily, idea, decision, project)
- SQLite database with FTS5 full-text search
- Semantic search with local ONNX embeddings (all-MiniLM-L6-v2, 30MB, CPU-only)
- Hybrid search (keyword + semantic with Reciprocal Rank Fusion)
- Auto-linking — AI discovers relationships between notes
- Auto-tagging via LLM
- Meeting intelligence — extract action items, decisions, people
- AI Chat — RAG-powered Q&A over your knowledge base
- Weekly digest generation
- Knowledge graph visualization (canvas-based force-directed)
- Calendar heatmap (365-day GitHub-style)
- Dark-themed React dashboard (7 pages, 11 components)
- Multi-provider AI support (Ollama, OpenAI, Anthropic, Bedrock)
- JWT authentication (optional)
- REST API with 25 endpoints
- Docker support
- Full OSS community files (Apache 2.0)
- GitHub Actions CI/CD with SAST, SCA, CodeQL
- Pre-commit hooks (ruff, bandit, gitleaks)
