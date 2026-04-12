# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.2] - 2026-04-12

### Added
- **OpenRouter support** — 27+ free models (e.g. `openai/gpt-oss-20b:free`, `google/gemma-4-27b`) via `ANVAYA_AI_PROVIDER=openrouter`.
- **Google AI (Gemini) support** — `ANVAYA_AI_PROVIDER=gemini` with models like `gemini-2.5-flash` on the free tier.
- **`ANVAYA_AI_API_BASE` env var** — configure custom LLM endpoints from Docker without editing config.yaml.
- **`ANVAYA_CORS_ORIGINS` env var** — set CORS origins via environment.
- **`litellm_kwargs()` helper** — centralized LiteLLM model/auth in `config.py`; all 15 AI modules use it.

### Changed
- **LLM provider table** in README — reordered with free tiers first (Ollama, Google AI, OpenRouter, Groq) before paid (OpenAI, Anthropic, Bedrock).
- **config.yaml.example** — documents all supported providers and env var overrides.
- **SHA-pinned actions** count corrected: 90 → 102.

### Fixed
- **Docker + external Ollama** — `ANVAYA_AI_API_BASE` was ignored; container always connected to `localhost:11434` (unreachable from inside Docker). Now properly reads env var.
- **OpenRouter model routing** — `openrouter/` prefix was never prepended; `api_base` was only passed for Ollama. All LiteLLM-compatible providers now work.

### Removed
- Duplicated model-string + provider-detection logic in 15 AI modules (net −138 lines).

## [0.3.1] - 2026-04-11

### Security
- Bump **litellm** to `>=1.83.0` (CVE-2026-35029, CVE-2026-35030) and pin **cryptography** `>=46.0.7` (CVE-2026-39892)
- **Vite** `^8.0.8` in the web app (addresses dev-server path issues in 8.0.0–8.0.4)
- CI: upgrade **pip** to `>=25.3` before audits; **npm audit** no longer ignores failures on high severity

### CI / supply chain
- Pin **CodeQL**, **Codecov**, **Trivy**, **Scorecard**, and **dependency-review** actions to full commit SHAs
- Add **Dependency Review** workflow on pull requests to `main`

### Tests
- Add unit tests for observability JSONL, retrieval helpers (vectors, CRAG, FTS query builder), and MCP tool callables

## [0.3.0] - 2026-04-11

### Added
- **Hybrid search stack** — FTS5 BM25 + sqlite-vec (with numpy fallback) + Reciprocal Rank Fusion + FlashRank (`ms-marco-MiniLM-L-12-v2`) re-ranking on the top candidate pool
- **MCP server** (`anvaya-mcp`) — tools: `search_graph`, `get_note_by_id`, `create_insight`, `get_related_nodes`; resource `anvaya://graph/viz`; stdio and SSE transports
- **CRAG-style chat** — retrieval confidence estimate; low-confidence answers get a deeper graph expansion pass and an explicit uncertainty hint
- **Entity resolution** — LLM-assisted merge for near-duplicate entities after extraction
- **Anvaya-Bridge** (optional extras) — Telegram / Discord bots with numeric user-ID whitelist calling the HTTP API
- **Meeting STT API** — `POST /api/v1/meeting/transcribe` when `anvaya[meeting]` (faster-whisper) is installed
- **Local observability** — append-only JSONL at `data/observability/traces.jsonl` when `ANVAYA_OBSERVABILITY=1`

### Changed
- Search API returns optional `rrf_score`, `rerank_score`, and `retrieval_confidence` on results; chat returns `retrieval_confidence`, `low_confidence`, `crag_expanded`

## [0.2.0] - 2026-04-11

### Added
- **Iteration 1: Graph-Aware RAG** — Chat follows knowledge graph connections 2 hops deep, pulling in cross-cutting context that flat search misses
- **Iteration 2: Entity Knowledge Graph** — Extracts people, projects, technologies, decisions, metrics as first-class entities with co-occurrence relationships
- **Iteration 3: Temporal Awareness** — Auto-detects time expressions ("last week", "since March", "yesterday") in chat and search queries
- **Iteration 4: Community Detection** — Label propagation clusters related notes into communities; proactive insights engine (5 types: overdue actions, hidden connections, orphan notes, stale hubs, trending entities)
- **Iteration 5: Cognitive Memory** — 4-tier memory system (sensory→episodic→semantic→procedural) with spreading activation; accessing a note boosts connected notes
- **Iteration 6: Compounding Intelligence** — Chat answers that synthesize from 2+ notes via graph traversal are auto-saved as "insight" notes, indexed and connected back to sources. Every interaction makes the graph smarter.
- Entity CRUD API endpoints (`/api/v1/entities/`)
- Proactive insights API (`/api/v1/insights/`)
- Community detection API (`/api/v1/communities/`)
- Memory tier API (`/api/v1/memory/`)
- Delete button on note cards with confirmation dialog
- Graph API now returns AI explanations and note titles
- Chat responses include `graph_hops` count and `compounded` insight info
- Purple sparkle badge in chat UI when an answer is compounded

### Fixed
- FTS5 crash on special characters in search queries (periods, dots)
- Bedrock model prefix duplication across all 9 AI modules
- TypeScript build errors in frontend components
- Graph API returning raw UUIDs instead of note titles
- Memory `record_access` crash on databases without new columns

### Changed
- Default LLM switched to Qwen 3 1.7B (better quality than Qwen 2.5 1.5B, 3x faster than Gemma 4 E2B on CPU)
- Test suite expanded from 0 to 115 tests across 13 files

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
- REST API with 25+ endpoints
- Docker support (standard + all-in-one with Ollama)
- Full OSS community files (Apache 2.0)
- GitHub Actions CI/CD with SAST, SCA, CodeQL, Trivy, cosign
- Pre-commit hooks (ruff, bandit, gitleaks)
- Dependabot (4 ecosystems: pip, npm, actions, docker)
- OpenSSF Scorecard workflow
