<div align="center">

# 🧠 Anvaya

**The AI second brain that actually thinks.**

*Open-source · Self-hostable · Knowledge-graph-powered · Runs locally*

*Release on `main`: **[v0.3.1](CHANGELOG.md)** (see `pyproject.toml`). Features below match that tree.*

<br/>

[![CI](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![Docker Publish](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/publish.yml/badge.svg)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/publish.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/ashish-mishra-ai/anvaya-ai/badge)](https://scorecard.dev/viewer/?uri=github.com/ashish-mishra-ai/anvaya-ai)
[![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai)
[![Coverage](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=coverage)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai)
[![Codecov](https://codecov.io/gh/ashish-mishra-ai/anvaya-ai/graph/badge.svg)](https://codecov.io/gh/ashish-mishra-ai/anvaya-ai)

[![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai)
[![Maintainability](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=sqale_rating)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai)
[![Vulnerabilities](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=vulnerabilities)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai)
[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![GHCR](https://img.shields.io/badge/container-ghcr.io-blue?logo=docker&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/pkgs/container/anvaya-ai)

[![CodeQL](https://img.shields.io/badge/CodeQL-analysis-3A6BB0?logo=github&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![Trivy](https://img.shields.io/badge/Trivy-scanned-00C9B7?logo=aquasecurity&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![Bandit](https://img.shields.io/badge/Bandit-SAST-yellow?logo=python&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![Semgrep](https://img.shields.io/badge/Semgrep-SAST-purple)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![SBOM](https://img.shields.io/badge/SBOM-CycloneDX-blue)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![Signed](https://img.shields.io/badge/images-cosign%20signed-4A154B?logo=sigstore&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/release.yml)
[![Harden Runner](https://img.shields.io/badge/Harden--Runner-StepSecurity-blue?logo=shield&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml)
[![SLSA 3](https://img.shields.io/badge/SLSA-Build_L3-green?logo=slsa&logoColor=white)](https://github.com/ashish-mishra-ai/anvaya-ai/attestations)

<br/>

[At a glance](#at-a-glance) · [Quick Start](#quick-start) · [How It Works](#how-it-works) · [Architecture](#architecture) · [Features](#features) · [Comparison](#comparison) · [Security](#security) · [Contributing](#contributing)

</div>

---

## The Problem

Note-taking tools store your thoughts. They don't *understand* them.

You take a meeting note on Monday. Write a decision on Wednesday. Capture an idea on Friday. Three related thoughts — but they sit in separate files, disconnected forever, because *you* didn't manually link them.

**Anvaya is different.** It builds a live knowledge graph from everything you write. Every note is automatically connected to related notes through semantic understanding — not keywords, not tags, not manual links. And it gets smarter over time: answers that synthesize across your notes are saved back as new knowledge, compounding your graph with every interaction.

The result: a second brain that surfaces connections you'd never find, answers questions grounded in *your* thinking, and produces weekly intelligence you can act on.

---

## At a glance

- **Hybrid retrieval** — FTS5 BM25 + sqlite-vec ANN + RRF + FlashRank (numpy fallback if the vec extension does not load)
- **Chat** — Same stack as search, plus **CRAG**: extra graph expansion when retrieval confidence is low, with explicit low-confidence hints
- **MCP** — `anvaya-mcp` (stdio or SSE) so agents and IDEs query your graph with tools + a graph resource
- **Optional add-ons** — append-only JSONL traces (`ANVAYA_OBSERVABILITY=1`)
- **Upcoming** — **Telegram / Discord bridge** (user-ID whitelist, `/ask`, inbox capture) and **local meeting recorder + STT** (Docker-friendly faster-whisper, Chat mic, API upload) — see [Optional integrations](#optional-integrations)
- **Entities** — Extraction plus LLM-assisted resolution for near-duplicate nodes
- **Privacy-by-default** — Local ONNX embeddings; only answer *synthesis* hits your LLM — see [Local-first privacy](#local-first-privacy-guardrails)

**Works with:** Ollama · OpenAI · Anthropic · AWS Bedrock · Groq · MCP clients · *(Telegram / Discord — [upcoming](#optional-integrations))*

---

## Quick Start

### Docker (recommended)

**Upcoming:** official images will ship **local meeting transcription** built in (faster-whisper + ffmpeg, no extra `pip`), with Whisper weights cached on the mounted volume (`/app/data/cache`) on first use.

```bash
# All-in-one: Anvaya + Ollama, zero config
docker compose -f docker/docker-compose.allinone.yml up -d
```

```bash
# Or standalone (bring your own Ollama)
docker run -d -p 8080:8080 -v anvaya-data:/app/data \
  -e ANVAYA_AI_PROVIDER=ollama \
  -e ANVAYA_AI_MODEL=qwen3:1.7b \
  ghcr.io/ashish-mishra-ai/anvaya-ai:main
```

Open [http://localhost:8080](http://localhost:8080).

### From source

```bash
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
pip install -e .
# Upcoming extras — meeting STT (`anvaya[meeting]`) + Telegram/Discord bridge (`anvaya[bridge]`); see Optional integrations
cd web && npm ci && npm run build && cd ..
uvicorn src.main:app --host 0.0.0.0 --port 8080
```

### LLM configuration

Anvaya defaults to **Ollama** — free, local, fully private. Switch providers via environment variables or the Settings UI:

| Provider | Config |
|----------|--------|
| **Ollama** (default) | `ANVAYA_AI_PROVIDER=ollama` · `ANVAYA_AI_MODEL=qwen3:1.7b` |
| Google AI (free) | `ANVAYA_AI_PROVIDER=gemini` · `ANVAYA_AI_MODEL=gemini-2.5-flash` · `ANVAYA_AI_API_KEY=AIza...` |
| OpenRouter (free) | `ANVAYA_AI_PROVIDER=openrouter` · `ANVAYA_AI_MODEL=openai/gpt-oss-20b:free` · `ANVAYA_AI_API_KEY=sk-or-...` · `ANVAYA_AI_API_BASE=https://openrouter.ai/api/v1` |
| Groq (free) | `ANVAYA_AI_PROVIDER=groq` · `ANVAYA_AI_MODEL=llama-3.1-8b-instant` · `ANVAYA_AI_API_KEY=gsk_...` |
| OpenAI | `ANVAYA_AI_PROVIDER=openai` · `ANVAYA_AI_MODEL=gpt-4o-mini` · `ANVAYA_AI_API_KEY=sk-...` |
| Anthropic | `ANVAYA_AI_PROVIDER=anthropic` · `ANVAYA_AI_MODEL=claude-3-haiku` · `ANVAYA_AI_API_KEY=sk-ant-...` |
| AWS Bedrock | `ANVAYA_AI_PROVIDER=bedrock` · `ANVAYA_AI_MODEL=us.anthropic.claude-3-5-haiku-20241022-v1:0` |

> **Note:** Embeddings always run locally via ONNX regardless of LLM choice. Your notes never leave your machine for search.

---

## How It Works

Anvaya uses a **seven-layer intelligence architecture** inspired by cognitive science and modern graph-based retrieval research. Each layer builds on the one below it — every interaction makes the system smarter.

<div align="center">

<img src="docs/architecture-layers.svg" alt="Anvaya Intelligence Architecture — 7 layers from hybrid search to compounding intelligence" width="800"/>

</div>

### What this means in practice

| Layer | What It Does | Why It Matters |
|-------|-------------|----------------|
| **Foundation** | **FTS5** BM25 + **sqlite-vec** ANN (numpy fallback) + ONNX embeddings + **RRF** fusion + **FlashRank** reranking | Lexical + dense retrieval merged and re-scored locally. No Elasticsearch, no cloud vector DB — one SQLite file, optional cross-encoder model cache under `data/models/`. |
| **Graph-Aware RAG** | 2-hop traversal from each search hit through the knowledge graph | Finds contextually related notes that flat vector search completely misses. Cross-cutting questions get dramatically better answers. |
| **Entity Knowledge Graph** | Extracts people, projects, technologies, decisions, metrics as first-class graph nodes | "What decisions involved Sarah?" works across all note types without manual tagging. |
| **Temporal Awareness** | Parses natural language time expressions into date ranges | "What did I decide last week" or "notes since March" just works — no date-picker needed. |
| **Community Detection** | Label propagation clusters notes into topic communities | Generates proactive insights: blind spots, emerging themes, cross-community bridges. |
| **Cognitive Memory** | 4 memory tiers (sensory → episodic → semantic → procedural) with decay + spreading activation | Accessing one note boosts connected notes — the same mechanism human associative memory uses. |
| **Compounding Intelligence** | Synthesized answers auto-saved as new insight notes with source attribution + embeddings | Your 100th question benefits from the answers to your first 99. The graph compounds with use. |

### Retrieval pipeline

Hybrid search is the default on `GET /api/v1/search`. Chat runs the same retrieval path; when CRAG-style retrieval confidence is low, the server expands through the graph before answering.

```mermaid
flowchart LR
  Q[Query] --> L[FTS5 BM25]
  Q --> D[sqlite-vec ANN]
  L --> RRF[RRF fusion]
  D --> RRF
  RRF --> FR[FlashRank rerank]
  FR --> C{Low confidence?}
  C -->|yes| G[Graph expand + CRAG]
  C -->|no| A[Context to LLM]
  G --> A
```

<details>
<summary><strong>Stack reference</strong> (same as diagram)</summary>

| Stage | Technology |
|-------|------------|
| Lexical | SQLite **FTS5** BM25 |
| Dense | **sqlite-vec** vec0 ANN (**numpy** fallback if the extension cannot load) |
| Fusion | **Reciprocal Rank Fusion** (RRF) |
| Re-rank | **FlashRank** cross-encoder (ONNX, cache under `data/models/flashrank`) |

</details>

---

## Architecture

<div align="center">

<img src="docs/architecture-system.svg" alt="Anvaya System Architecture — Frontend, API, AI Engine, LLM Gateway, Storage, Embeddings" width="800"/>

</div>

| Component | Technology | Details |
|-----------|-----------|---------|
| **Backend** | Python 3.12 + FastAPI | Async, fully typed, ~66 REST endpoints across 16 API modules |
| **Database** | SQLite + FTS5 + sqlite-vec | Zero-config, embedded: BM25, ANN vectors, and graph in one file |
| **Embeddings** | ONNX `all-MiniLM-L6-v2` | 30MB, CPU-only, always local — no PyTorch, no GPU required |
| **LLM** | LiteLLM gateway | One interface to Ollama, OpenAI, Anthropic, AWS Bedrock, Groq, Google AI, OpenRouter |
| **Frontend** | React 19 + TypeScript + Tailwind v4 | 7 pages, 11 components, force-directed knowledge graph visualization |
| **Build** | Vite | Sub-second HMR, optimized production bundles |
| **AI Engine** | 28 Python modules under `src/ai/` (excluding `__init__.py`) | Hybrid retrieval, graph RAG, **CRAG** gating, entity extraction + **resolution**, temporal parsing, communities, cognitive memory, compounding, meeting intelligence, weekly digest, blind spots, contradictions, optional traces |
| **Agents & chat apps** | MCP (`anvaya-mcp`); **bridge — upcoming** | stdio/SSE MCP today; Telegram/Discord whitelist bots (**upcoming**) calling the same HTTP API |

### Resource footprint

| Metric | Value |
|--------|-------|
| Install size | < 100 MB (excluding LLM) |
| Memory (idle) | < 200 MB |
| Startup time | ~ 3 seconds |
| Embedding model | 30 MB ONNX (CPU) |
| Database | Single SQLite file |
| External dependencies | Zero (optionally: an LLM) |

---

## Optional integrations

Expand for MCP and observability today. **Telegram / Discord** and **meeting recorder + STT** are **upcoming** (documented below for early adopters). Operators & power users.

<details>
<summary><strong>MCP</strong> — <code>anvaya-mcp</code> for Claude Desktop, Cursor, remote SSE</summary>

| | |
|---|---|
| **stdio** | `anvaya-mcp --transport stdio` — set `ANVAYA_CONFIG` or run from project root so `config.yaml` resolves. |
| **SSE** | `anvaya-mcp --transport sse --host 127.0.0.1 --port 8765` — defaults to localhost. For network exposure, set **`ANVAYA_MCP_TOKEN`** and pass **`Authorization: Bearer`** with that secret; binding to **`0.0.0.0`** without a token is blocked unless **`ANVAYA_MCP_INSECURE_PUBLIC_BIND=1`** (see [SECURITY.md](SECURITY.md)). |

**Tools:** `search_graph` (hybrid pipeline), `get_note_by_id`, `get_related_nodes` (1–2 hop graph context), `create_insight` (new note + background graph processing). **Resource:** `anvaya://graph/viz` — live graph JSON for visualization clients.

</details>

<details>
<summary><strong>Telegram / Discord bridge</strong> — <em>upcoming</em> · whitelist + <code>/ask</code></summary>

**Status: upcoming.** Planned experience: `pip install 'anvaya[bridge]'`, then set `ANVAYA_BRIDGE_MODE` (`telegram` or `discord`), the bot token (`ANVAYA_TELEGRAM_BOT` / `ANVAYA_DISCORD_BOT`), and **numeric allowlists** (`ANVAYA_TELEGRAM_IDS` / `ANVAYA_DISCORD_IDS`, comma-separated). Point `ANVAYA_BRIDGE_API` at your public API URL; optional `ANVAYA_BRIDGE_TOKEN` if the API expects JWT.

- **`/ask …`** — hybrid search, matching note titles (Telegram up to ~4k chars; Discord ~2k).
- **Plain text** — saved as an inbox note (`Inbox from Telegram` / `Inbox from Discord`).
- **Voice (Telegram)** — planned: voice messages downloaded and sent to `POST /api/v1/meeting/transcribe` on the server (together with **upcoming** meeting STT in Docker / `anvaya[meeting]`).
- **Audio (Discord)** — planned: first audio attachment transcribed the same way.

Expose the API with **[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/)**: `cloudflared tunnel --url http://127.0.0.1:8080` (no router port forwarding).

</details>

<details>
<summary><strong>Meeting transcription</strong> — <em>upcoming</em> · API + Chat mic</summary>

**Status: upcoming.** Planned: **Docker** images include faster-whisper (no separate `pip`); **from source**, `pip install 'anvaya[meeting]'`. **`POST /api/v1/meeting/transcribe`** will accept multipart audio (webm/ogg/wav). The **Chat** UI will support **mic recording** (start/stop) and **file upload**. Tune **`ANVAYA_WHISPER_MODEL`**, **`ANVAYA_WHISPER_DEVICE`**, **`ANVAYA_WHISPER_COMPUTE`** when shipped.

</details>

<details>
<summary><strong>Observability</strong> — opt-in JSONL</summary>

Set **`ANVAYA_OBSERVABILITY=1`** to append structured JSON lines to **`data/observability/traces.jsonl`** (search spans, LLM spans — import into LangSmith, Arize Phoenix, or your own pipeline). No cloud telemetry is sent by default.

</details>

---

## Local-first privacy guardrails

- **Embeddings** run on-device (ONNX MiniLM); note text for search is never sent to a cloud embedding API unless you explicitly switch `embeddings.provider` in config.
- **Hybrid retrieval** scores happen locally; only chat *synthesis* calls your configured LLM (Ollama, OpenAI, Bedrock, Google AI, OpenRouter, etc.).
- **Sanitization before the LLM**: chat prompts use truncated note excerpts and graph edge explanations — not your full database. When the **upcoming** Telegram/Discord bridge ships, run it over HTTPS tunnels and **never** disable the user-ID whitelist on production accounts.
- **No product telemetry** in the server; observability is **opt-in** and writes only to paths you control.

---

## Features

<table>
<tr><td>

### 🧠 Intelligence
- Hybrid search (BM25 + sqlite-vec + RRF + FlashRank)
- CRAG-style chat — extra graph expansion when retrieval confidence is low
- Graph-aware RAG (2-hop traversal)
- Entity extraction + LLM-assisted **entity resolution** (merge near-duplicates)
- Natural language temporal queries
- Community detection + proactive insights
- Cognitive memory with spreading activation
- Compounding intelligence loop

</td><td>

### 📝 Productivity
- Markdown editor, 6 note types
- Auto-linking on every save
- Meeting intelligence (action items, decisions) · **local STT + Chat mic recorder — upcoming**
- AI-generated weekly digest
- Interactive knowledge graph
- Calendar heatmap
- **MCP server** — agents query your graph via tools + `anvaya://graph/viz`
- **Telegram / Discord bridge** — `/ask` search or inbox capture (ID whitelist) — **upcoming**


</td></tr>
<tr><td>

### 🔒 Privacy
- 100% local-capable (Ollama)
- On-device ONNX embeddings; hybrid scores computed locally
- Single-file SQLite database
- No product telemetry — **opt-in** JSONL traces only to paths you control
- Your data stays your data

</td><td>

### ⚡ Performance
- < 200 MB RAM idle
- 3-second startup
- < 100 MB install
- No PyTorch, no CUDA required
- CPU-only inference

</td></tr>
</table>

---

## Screenshots

<div align="center">

<img src="docs/screenshots/demo.gif" alt="Anvaya demo — dashboard, notes, knowledge graph, chat, calendar" width="800"/>

</div>

| | |
|---|---|
| **Home Dashboard** | **Notes** |
| ![Home](docs/screenshots/01-home.png) | ![Notes](docs/screenshots/02-notes.png) |
| **Knowledge Graph** | **Graph Connections** |
| ![Graph](docs/screenshots/03-graph.png) | ![Connections](docs/screenshots/03b-graph-connections.png) |
| **Chat** | **Calendar** |
| ![Chat](docs/screenshots/06-chat.png) | ![Calendar](docs/screenshots/05-calendar.png) |

---

## Security

Every commit runs through a **14-job CI pipeline** covering code quality, SAST, SCA, container scanning, and license compliance. Released images are signed with cosign/Sigstore and include SLSA Build Level 3 provenance via GitHub artifact attestations. All 102 GitHub Actions references are pinned to commit SHAs.

For the full breakdown of our CI pipeline, supply chain security measures, release pipeline, and testing strategy, see **[Security & Supply Chain](docs/SECURITY_AND_SUPPLY_CHAIN.md)**.

See [SECURITY.md](SECURITY.md) for our vulnerability disclosure policy.

---

## Comparison

| | Anvaya | Typical SaaS AI notes |
|---|--------|------------------------|
| **Your data** | Self-host, single SQLite file | Cloud account |
| **Retrieval** | Hybrid BM25 + dense + rerank + graph | Varies |
| **Agents** | MCP + **bridge — upcoming** | Limited / closed |

[Full comparison table (Obsidian, Mem, Notion AI, Reflect)](docs/COMPARISON.md)

---

## Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

- 🐛 [Report a bug](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=bug_report.yml)
- 💡 [Request a feature](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=feature_request.yml)

## License

[Apache 2.0](LICENSE)

---

<div align="center">

**Anvaya** (अन्वय) — Sanskrit for *connection, logical sequence, tracing back*.

</div>
