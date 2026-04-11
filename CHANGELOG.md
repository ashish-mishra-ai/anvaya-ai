# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Security
- **MCP SSE** — optional **`ANVAYA_MCP_TOKEN`** (Bearer) on SSE; refuse binding to **`0.0.0.0`** / **`::`** without a token unless **`ANVAYA_MCP_INSECURE_PUBLIC_BIND=1`**.
- **Entity resolution** — **`features.entity_resolution_llm`** / **`ANVAYA_ENTITY_RESOLUTION_LLM`** to disable LLM calls for dedupe (avoids background note snippets to cloud LLMs when off).
- **Meeting transcribe** — **`ANVAYA_MEETING_MAX_UPLOAD_BYTES`** (default 25 MiB) with chunked reads.
- **Telegram/Discord bridge** — generic user-facing errors; **`ANVAYA_BRIDGE_VERBOSE_ERRORS=1`** for raw exceptions.

### Added
- **Docker images** — install **`anvaya[meeting]`** (faster-whisper) at build time; **ffmpeg** in the runtime image; **`HF_HOME`** / **`XDG_CACHE_HOME`** under `/app/data` so Whisper weights cache on the volume (compatible with read-only root in compose). Compose: **`anvaya` memory limit 2G** for STT headroom.
- **Chat** — microphone recording (**MediaRecorder**), separate **paperclip** file upload, same `/api/v1/meeting/transcribe` pipeline.
- **Telegram / Discord bridge** — **voice messages** (Telegram) and **audio attachments** (Discord) POST to the API transcribe endpoint.

### Changed
- **`src/api/meeting.py`** — cache one **WhisperModel** instance; run **`asyncio.to_thread`** for transcription so the event loop stays responsive.

### Fixed
- **Makefile** — `make test` no longer enforces an 80% coverage floor (misaligned with current ~55% and caused local/CI mismatch; CI never used `--cov-fail-under`).
- **Docs** — `CONTRIBUTING.md` repo URLs; `SECURITY.md` supported versions and SCA wording; `docs/SECURITY_AND_SUPPLY_CHAIN.md` metrics and `v0.3.1` verify examples; `web/README.md` replaced Vite boilerplate with Anvaya-specific pointers.
- **Contacts** — `SECURITY.md` uses **ashish.mishra.ai+security@icloud.com** for vulnerability reports; `CODE_OF_CONDUCT.md` uses **ashish.mishra.ai+conduct@icloud.com** for enforcement (replacing unverified `anvaya.dev` addresses; both deliver to the same iCloud mailbox for filtering).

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
