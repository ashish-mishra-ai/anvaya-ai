<div align="center">

# 🧠 Anvaya

**The AI second brain that actually thinks.**

*Open-source · Self-hostable · Knowledge-graph-powered · Runs locally*

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://python.org)
[![CI](https://img.shields.io/github/actions/workflow/status/ashish-mishra-ai/anvaya-ai/ci.yml?label=CI)](https://github.com/ashish-mishra-ai/anvaya-ai/actions)

[How It Works](#how-it-works) · [Features](#features) · [Quick Start](#quick-start) · [Architecture](#architecture) · [Contributing](#contributing)

</div>

---

## The Problem

Note-taking tools store your thoughts. They don't *understand* them.

You take a meeting note on Monday. Write a decision on Wednesday. Capture an idea on Friday. Three related thoughts — but they sit in separate files, disconnected forever, because *you* didn't manually link them.

**Anvaya is different.** It builds a live knowledge graph from everything you write. Every note is automatically connected to related notes through semantic understanding — not keywords, not tags, not manual links. And it gets smarter over time: answers that synthesize across your notes are saved back as new knowledge, compounding your graph with every interaction.

The result: a second brain that surfaces connections you'd never find, answers questions grounded in *your* thinking, and produces weekly intelligence you can act on.

## How It Works

Anvaya uses a six-layer intelligence architecture. Each layer builds on the one below it:

```
┌─────────────────────────────────────────────┐
│  6. Compounding Intelligence                │ ← Answers become new indexed knowledge
├─────────────────────────────────────────────┤
│  5. Cognitive Memory + Spreading Activation │ ← Notes gain importance through use
├─────────────────────────────────────────────┤
│  4. Community Detection + Proactive Insights│ ← Clusters emerge, blind spots found
├─────────────────────────────────────────────┤
│  3. Temporal Awareness                      │ ← "What did I think about X last week?"
├─────────────────────────────────────────────┤
│  2. Entity Knowledge Graph                  │ ← People, projects, decisions extracted
├─────────────────────────────────────────────┤
│  1. Graph-Aware RAG                         │ ← Multi-hop traversal, not flat search
├─────────────────────────────────────────────┤
│  0. Semantic Embeddings + FTS5              │ ← Hybrid search foundation
└─────────────────────────────────────────────┘
```

### What this means in practice

**Graph-Aware RAG** — When you ask a question, Anvaya doesn't just find the top-5 matching notes. It traverses 2 hops through the knowledge graph from each result, pulling in *contextually related* notes that flat search would miss entirely. Cross-cutting questions ("How does our platform strategy relate to the hiring plan?") get dramatically better answers.

**Entity Knowledge Graph** — Every note is scanned for people, projects, technologies, decisions, and metrics. These become first-class nodes in the graph with co-occurrence relationships. Ask "What decisions involved Sarah?" and get results across all note types.

**Temporal Awareness** — Queries like "what did I decide last week", "notes since March", or "yesterday's meeting" are automatically parsed into date ranges. No date-picker UI needed.

**Community Detection** — Notes naturally cluster into topic communities through their connections. Anvaya detects these clusters and generates proactive insights: blind spots (topics you haven't revisited), emerging themes, and cross-community bridges.

**Cognitive Memory** — Notes exist in memory tiers (sensory → episodic → semantic → procedural) with decay rates. Frequently accessed notes get promoted. Opening one note activates connected notes through *spreading activation* — the same mechanism human memory uses.

**Compounding Intelligence** — When you ask a question and the answer synthesizes across 2+ source notes via graph traversal, that answer is automatically saved as a new "insight" note — with source attribution, embeddings, graph connections, and entity extraction. Every interaction genuinely makes the knowledge graph smarter. Your 100th question benefits from the answers to your first 99.

## Screenshots

<details>
<summary>📸 Click to expand</summary>

### Home Dashboard
![Home](docs/screenshots/01-home.png)

### Notes
![Notes](docs/screenshots/02-notes.png)

### Knowledge Graph
![Graph](docs/screenshots/03-graph.png)

### Calendar Heatmap
![Calendar](docs/screenshots/04-calendar.png)

</details>

## Features

### Core
- **📝 Smart notes** — Markdown editor with 6 note types (note, meeting, decision, idea, project, journal)
- **🔗 Auto-linking** — Semantic connections discovered automatically on every save
- **🕸️ Knowledge graph** — Interactive force-directed visualization with AI-generated connection explanations
- **🔍 Hybrid search** — FTS5 keyword + ONNX semantic + reciprocal rank fusion
- **💬 AI chat** — RAG-grounded Q&A with source citations and graph traversal

### Intelligence
- **🧠 Graph-aware RAG** — 2-hop graph traversal finds context flat search misses
- **👤 Entity extraction** — People, projects, tech, decisions, metrics as first-class graph nodes
- **🕐 Temporal queries** — Natural language time expressions ("last week", "since March")
- **🏘️ Community detection** — Auto-clustering with proactive insights and blind spot detection
- **💡 Spreading activation** — Accessing a note boosts connected notes proportional to connection strength
- **✨ Compounding intelligence** — Synthesized answers become indexed knowledge with full attribution

### Productivity
- **📋 Meeting intelligence** — Auto-extracts action items, decisions, and participants
- **📊 Weekly digest** — AI-generated summary of themes, insights, and connections
- **📅 Calendar heatmap** — GitHub-style activity tracking
- **🎨 Dark theme** — Designed for focus

### Privacy & Performance
- **🔒 Local-first** — runs entirely on your machine with Ollama
- **⚡ Lightweight** — <200MB RAM, starts in 3 seconds, no PyTorch
- **🧮 Local embeddings** — 30MB ONNX model (all-MiniLM-L6-v2), always on-device regardless of LLM choice
- **🔌 Any LLM** — Ollama (default), OpenAI, Anthropic, AWS Bedrock via LiteLLM

## Quick Start

### Docker (recommended)

```bash
# All-in-one: Anvaya + Ollama, zero config
docker run -d -p 8080:8080 -v anvaya-data:/app/data anvaya/anvaya:allinone
```

```bash
# Or with Docker Compose
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
docker compose -f docker/docker-compose.yml up -d
```

Open [http://localhost:8080](http://localhost:8080). Ollama downloads a small model (~1.4GB) on first start.

### From source

```bash
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
pip install -e .
cd web && npm ci && npm run build && cd ..
uvicorn src.main:app --host 0.0.0.0 --port 8080
```

### LLM Configuration

Anvaya defaults to **Ollama** (free, local, private). Configure in Settings or via environment:

```bash
# Default: Ollama (local)
ANVAYA_AI_PROVIDER=ollama
ANVAYA_AI_MODEL=qwen3:1.7b

# OpenAI
ANVAYA_AI_PROVIDER=openai
ANVAYA_AI_MODEL=gpt-4o-mini
ANVAYA_AI_API_KEY=sk-...

# Anthropic
ANVAYA_AI_PROVIDER=anthropic
ANVAYA_AI_MODEL=claude-3-haiku
ANVAYA_AI_API_KEY=sk-ant-...

# AWS Bedrock
ANVAYA_AI_PROVIDER=bedrock
ANVAYA_AI_MODEL=us.anthropic.claude-3-5-haiku-20241022-v1:0
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌───────────────┐
│  React SPA  │────▶│  FastAPI     │────▶│  SQLite       │
│  TypeScript │     │  25 endpoints│     │  FTS5 + vec   │
│  Tailwind   │     │  async/await │     │  embeddings   │
└─────────────┘     └──────┬───────┘     └───────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │  ONNX    │ │  LiteLLM │ │  AI      │
        │  30MB    │ │  any LLM │ │  modules │
        │  CPU     │ │  gateway │ │  7 layers│
        └──────────┘ └──────────┘ └──────────┘
```

| Component | Technology | Why |
|-----------|-----------|-----|
| Backend | Python 3.12 + FastAPI | Async, typed, fast |
| Database | SQLite + FTS5 | Zero-config, embedded, full-text search built in |
| Vector search | ONNX all-MiniLM-L6-v2 | 30MB, CPU-only, no PyTorch dependency |
| LLM gateway | LiteLLM | One interface to any provider |
| Frontend | React 19 + TypeScript + Tailwind CSS v4 | Modern, fast, dark theme |
| Build | Vite | Sub-second HMR |

**Total install size**: <100MB (excluding LLM model)
**Memory usage**: <200MB idle
**Startup time**: ~3 seconds

## CI/CD & Security

Every commit runs through a 12-job pipeline:

- **Code quality**: ruff lint + format, mypy type checking
- **Security scanning**: Bandit SAST, Semgrep, CodeQL, gitleaks secret scanning
- **Supply chain**: pip-audit, npm audit, license compliance check
- **Tests**: pytest with coverage reporting
- **Container**: Docker build + Trivy vulnerability scan
- **Artifacts**: CycloneDX SBOM, security reports

All 73 GitHub Actions are **pinned to commit SHAs** (not mutable tags). Container images are **signed with cosign/Sigstore**.

## Contributing

Contributions welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

- 🐛 [Report a bug](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=bug_report.yml)
- 💡 [Request a feature](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=feature_request.yml)

## Security

See [SECURITY.md](SECURITY.md) for our vulnerability disclosure policy.

## License

[Apache 2.0](LICENSE)

---

<div align="center">

**Anvaya** (अन्वय) — Sanskrit for *connection, logical sequence, tracing back*.

</div>
