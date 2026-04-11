<div align="center">

# 🧠 Anvaya

**The AI second brain that actually thinks.**

*Open-source · Self-hostable · Knowledge-graph-powered · Runs locally*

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

[How It Works](#how-it-works) · [Architecture](#architecture) · [Quick Start](#quick-start) · [Features](#features) · [Security](#cicd--security) · [Contributing](#contributing)

</div>

---

## The Problem

Note-taking tools store your thoughts. They don't *understand* them.

You take a meeting note on Monday. Write a decision on Wednesday. Capture an idea on Friday. Three related thoughts — but they sit in separate files, disconnected forever, because *you* didn't manually link them.

**Anvaya is different.** It builds a live knowledge graph from everything you write. Every note is automatically connected to related notes through semantic understanding — not keywords, not tags, not manual links. And it gets smarter over time: answers that synthesize across your notes are saved back as new knowledge, compounding your graph with every interaction.

The result: a second brain that surfaces connections you'd never find, answers questions grounded in *your* thinking, and produces weekly intelligence you can act on.

---

## How It Works

Anvaya uses a **six-layer intelligence architecture** inspired by cognitive science and modern graph-based retrieval research. Each layer builds on the one below it — every interaction makes the system smarter.

<div align="center">

<img src="docs/architecture-layers.svg" alt="Anvaya Intelligence Architecture — 7 layers from hybrid search to compounding intelligence" width="800"/>

</div>

### What this means in practice

| Layer | What It Does | Why It Matters |
|-------|-------------|----------------|
| **Graph-Aware RAG** | 2-hop traversal from each search hit through the knowledge graph | Finds contextually related notes that flat vector search completely misses. Cross-cutting questions get dramatically better answers. |
| **Entity Knowledge Graph** | Extracts people, projects, technologies, decisions, metrics as first-class graph nodes | "What decisions involved Sarah?" works across all note types without manual tagging. |
| **Temporal Awareness** | Parses natural language time expressions into date ranges | "What did I decide last week" or "notes since March" just works — no date-picker needed. |
| **Community Detection** | Label propagation clusters notes into topic communities | Generates proactive insights: blind spots, emerging themes, cross-community bridges. |
| **Cognitive Memory** | 4 memory tiers (sensory → episodic → semantic → procedural) with decay + spreading activation | Accessing one note boosts connected notes — the same mechanism human associative memory uses. |
| **Compounding Intelligence** | Synthesized answers auto-saved as new insight notes with source attribution + embeddings | Your 100th question benefits from the answers to your first 99. The graph compounds with use. |

---

## Architecture

<div align="center">

<img src="docs/architecture-system.svg" alt="Anvaya System Architecture — Frontend, API, AI Engine, LLM Gateway, Storage, Embeddings" width="800"/>

</div>

| Component | Technology | Why |
|-----------|-----------|-----|
| **Backend** | Python 3.12 + FastAPI | Async, fully typed, 25 REST endpoints |
| **Database** | SQLite + FTS5 | Zero-config, embedded, full-text + vector in single file |
| **Embeddings** | ONNX `all-MiniLM-L6-v2` | 30MB, CPU-only, always local — no PyTorch |
| **LLM** | LiteLLM gateway | One interface to Ollama, OpenAI, Anthropic, Bedrock |
| **Frontend** | React 19 + TypeScript + Tailwind v4 | 7 pages, 11 components, force-directed graph viz |
| **Build** | Vite | Sub-second HMR |
| **AI Engine** | 7 custom modules | Graph RAG, entities, temporal, communities, memory, activation, compounding |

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

## Quick Start

### Docker (recommended)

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
cd web && npm ci && npm run build && cd ..
uvicorn src.main:app --host 0.0.0.0 --port 8080
```

### LLM Configuration

Anvaya defaults to **Ollama** — free, local, fully private. Switch providers via env or Settings UI:

| Provider | Config |
|----------|--------|
| **Ollama** (default) | `ANVAYA_AI_PROVIDER=ollama` · `ANVAYA_AI_MODEL=qwen3:1.7b` |
| OpenAI | `ANVAYA_AI_PROVIDER=openai` · `ANVAYA_AI_MODEL=gpt-4o-mini` · `ANVAYA_AI_API_KEY=sk-...` |
| Anthropic | `ANVAYA_AI_PROVIDER=anthropic` · `ANVAYA_AI_MODEL=claude-3-haiku` · `ANVAYA_AI_API_KEY=sk-ant-...` |
| AWS Bedrock | `ANVAYA_AI_PROVIDER=bedrock` · `ANVAYA_AI_MODEL=us.anthropic.claude-3-5-haiku-20241022-v1:0` |

> **Note:** Embeddings always run locally via ONNX regardless of LLM choice. Your notes never leave your machine for search.

---

## Features

<table>
<tr><td>

### 🧠 Intelligence
- Graph-aware RAG (2-hop traversal)
- Entity knowledge graph extraction
- Natural language temporal queries
- Community detection + proactive insights
- Cognitive memory with spreading activation
- Compounding intelligence loop

</td><td>

### 📝 Productivity
- Markdown editor, 6 note types
- Auto-linking on every save
- Meeting intelligence (action items, decisions)
- AI-generated weekly digest
- Interactive knowledge graph
- Calendar heatmap

</td></tr>
<tr><td>

### 🔒 Privacy
- 100% local-capable (Ollama)
- On-device ONNX embeddings
- Single-file SQLite database
- No telemetry, no cloud dependency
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

<details>
<summary>📸 Click to expand</summary>
<br/>

| | |
|---|---|
| **Home Dashboard** | **Notes** |
| ![Home](docs/screenshots/01-home.png) | ![Notes](docs/screenshots/02-notes.png) |
| **Knowledge Graph** | **Calendar** |
| ![Graph](docs/screenshots/03-graph.png) | ![Calendar](docs/screenshots/04-calendar.png) |

</details>

---

## CI/CD & Security

Every commit runs through a **15-job security pipeline**:

| Category | Tools | Status |
|----------|-------|--------|
| **Code Quality** | SonarCloud (bugs, smells, duplication) | [![Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai) |
| **Static Analysis** | Ruff (lint + format), mypy (types) | [![CI](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/ci.yml) |
| **Coverage** | pytest-cov → Codecov + SonarCloud | [![Coverage](https://sonarcloud.io/api/project_badges/measure?project=ashish-mishra-ai_anvaya-ai&metric=coverage)](https://sonarcloud.io/summary/new_code?id=ashish-mishra-ai_anvaya-ai) |
| **SAST** | Bandit, Semgrep, CodeQL | ✅ |
| **Secret Scanning** | gitleaks (pre-commit + CI) | ✅ |
| **SCA** | pip-audit, npm audit | ✅ |
| **Container Security** | Trivy (image + filesystem) | ✅ |
| **License Compliance** | pip-licenses (Apache/MIT/BSD) | ✅ |
| **SBOM** | CycloneDX (JSON) | ✅ |
| **Supply Chain** | OpenSSF Scorecard, Dependabot (4 ecosystems) | [![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/ashish-mishra-ai/anvaya-ai/badge)](https://scorecard.dev/viewer/?uri=github.com/ashish-mishra-ai/anvaya-ai) |
| **Build Provenance** | GitHub artifact attestation (SLSA) | ✅ |
| **CI Hardening** | StepSecurity harden-runner (egress audit) | ✅ |
| **Image Signing** | cosign / Sigstore | ✅ |
| **Container Registry** | GHCR (auto-publish on main) | [![Docker Publish](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/publish.yml/badge.svg)](https://github.com/ashish-mishra-ai/anvaya-ai/actions/workflows/publish.yml) |

All GitHub Actions are **pinned to commit SHAs** — not mutable tags.

---

## Comparison

| Feature | Anvaya | Obsidian + AI | Mem | Notion AI | Reflect |
|---------|--------|--------------|-----|-----------|---------|
| Graph-aware RAG | ✅ 2-hop traversal | ❌ flat search | ❌ | ❌ | ❌ |
| Entity extraction | ✅ auto, 5 types | ❌ manual tags | partial | ❌ | ❌ |
| Community detection | ✅ label propagation | ❌ | ❌ | ❌ | ❌ |
| Spreading activation | ✅ cognitive model | ❌ | ❌ | ❌ | ❌ |
| Compounding intelligence | ✅ auto-saved insights | ❌ | ❌ | ❌ | ❌ |
| Self-hostable | ✅ Docker / bare metal | ✅ desktop app | ❌ SaaS | ❌ SaaS | ❌ SaaS |
| Local LLM support | ✅ Ollama default | plugin | ❌ | ❌ | ❌ |
| Open source | ✅ Apache 2.0 | ❌ proprietary | ❌ | ❌ | ❌ |
| Runs without internet | ✅ fully offline | ✅ (no AI) | ❌ | ❌ | ❌ |
| Install size | < 100 MB | ~ 400 MB | N/A | N/A | N/A |

---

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

Built with ❤️ and graph theory.

</div>
