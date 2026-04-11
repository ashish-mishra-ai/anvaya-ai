<div align="center">

# 🧠 Anvaya

**Your AI-Powered Second Brain**

*Open-source, self-hostable, lightweight. Your notes, thinking for you.*

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://python.org)
[![CI](https://img.shields.io/github/actions/workflow/status/ashish-mishra-ai/anvaya-ai/ci.yml?label=CI)](https://github.com/ashish-mishra-ai/anvaya-ai/actions)
[![codecov](https://img.shields.io/badge/coverage-80%25+-green.svg)]()

[Features](#features) · [Quick Start](#quick-start) · [Documentation](#documentation) · [Contributing](#contributing)

</div>

---

## Screenshots

<details>
<summary>📸 Click to see all screenshots</summary>

### Home Dashboard
![Home](docs/screenshots/01-home.png)
*14 notes, 39 auto-discovered connections, quick capture, recent activity*

### Notes
![Notes](docs/screenshots/02-notes.png)
*Color-coded type badges, search, filter by type, preview cards*

### Knowledge Graph
![Graph](docs/screenshots/03-graph.png)
*Force-directed graph showing semantic connections between notes. Clusters form naturally.*

### Calendar Heatmap
![Calendar](docs/screenshots/04-calendar.png)
*GitHub-style contribution graph for your note-taking activity*

</details>

## Why Anvaya?

Every second brain tool is either dumb storage or closed-source AI. Anvaya is different:

- **🔒 Local-first** — your data stays on your machine
- **🧠 AI-native** — not an afterthought, the foundation
- **⚡ Lightweight** — <200MB RAM, starts in 3 seconds
- **🔗 Auto-connecting** — AI discovers relationships you'd never find
- **📊 Produces outputs** — weekly digests, action items, not just storage
- **🆓 Open source** — Apache 2.0, forever free

### vs. the Competition

| Feature | Anvaya | Obsidian | Notion | Mem.ai | Reflect |
|---------|--------|----------|--------|--------|---------|
| AI-native | ✅ | ❌ | Partial | ✅ | ✅ |
| Self-hostable | ✅ | N/A | ❌ | ❌ | ❌ |
| Open source | ✅ | ❌ | ❌ | ❌ | ❌ |
| Auto-linking | ✅ | Manual | ❌ | ✅ | ✅ |
| Knowledge graph | ✅ | Plugin | ❌ | ❌ | ❌ |
| Weekly digests | ✅ | ❌ | ❌ | ❌ | ❌ |
| Meeting intelligence | ✅ | ❌ | ❌ | ❌ | ❌ |
| Local AI option | ✅ (Ollama) | ❌ | ❌ | ❌ | ❌ |
| Free | ✅ | Freemium | Freemium | $24/mo | $10/mo |
| Lightweight (<200MB) | ✅ | ❌ | N/A | N/A | N/A |

## Features

### 📝 Smart Note-Taking
Markdown-first editor with live preview, templates for meetings, daily journals, ideas, decisions, and projects.

### 🔗 Auto-Linking
Every note you save is automatically connected to related notes. Not just keyword matching — *semantic* understanding. "That debugging session from last month is connected to today's architecture review."

### 🕸️ Knowledge Graph
Beautiful interactive visualization of how all your thoughts connect. Watch your knowledge grow.

### 🔍 Hybrid Search
Keyword + semantic + AI search fused together. Find notes by meaning, not just words.

### 💬 AI Chat
Ask questions about your notes in natural language. Get grounded answers with source citations.

### 📋 Meeting Intelligence
Tag a note as "meeting" and Anvaya automatically extracts action items, decisions, and people.

### 📊 Weekly Digest
Every Sunday, get an AI-generated summary of your week: themes, insights, action items, connections discovered.

### 📅 Calendar Heatmap
GitHub-style contribution graph for your notes. Track your knowledge-building streaks.

## Quick Start

### 🐳 All-in-One Docker (Ollama included — just run!)
```bash
docker run -d -p 8080:8080 -v anvaya-data:/app/data anvaya/anvaya:allinone
# Open http://localhost:8080
# Ollama + llama3.2 auto-downloads on first start (~2GB model)
```

### Docker Compose (Anvaya + Ollama as separate services)
```bash
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
docker compose -f docker/docker-compose.yml up -d
# Open http://localhost:8080
```

### Lightweight Docker (bring your own LLM)
```bash
docker run -d -p 8080:8080 -v anvaya-data:/app/data anvaya/anvaya:latest
# Works with any OpenAI-compatible API — configure in Settings
```

### From source
```bash
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
pip install -e .
uvicorn src.main:app --host 0.0.0.0 --port 8080
# Open http://localhost:8080
```

### Configure AI

Anvaya works with **any** LLM provider — local or cloud:

```yaml
# config.yaml — choose your provider:

# Option 1: Ollama (free, local, private)
ai:
  provider: "ollama"
  model: "llama3.2"
  api_base: "http://localhost:11434"

# Option 2: OpenAI
ai:
  provider: "openai"
  model: "gpt-4o-mini"
  api_key: "sk-..."

# Option 3: Anthropic
ai:
  provider: "anthropic"
  model: "claude-3-haiku"
  api_key: "sk-ant-..."
```

## Documentation

- [Product Requirements](docs/PRD.md)
- [API Reference](docs/api.md) (coming soon)
- [Architecture](docs/architecture.md) (coming soon)
- [Self-Hosting Guide](docs/self-hosting.md) (coming soon)

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.12, FastAPI |
| Database | SQLite (with FTS5 + vector search) |
| AI Gateway | LiteLLM (any LLM provider) |
| Embeddings | ONNX Runtime (30MB, CPU-only) or external API |
| Frontend | React, TypeScript, Tailwind CSS, Vite |

## Contributing

We love contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

- 🐛 [Report a bug](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=bug_report.yml)
- 💡 [Request a feature](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=feature_request.yml)
- 📖 [Improve docs](https://github.com/ashish-mishra-ai/anvaya-ai/issues?q=label%3Adocumentation)

## Security

See [SECURITY.md](SECURITY.md) for our security policy and how to report vulnerabilities.

## License

Apache 2.0 — see [LICENSE](LICENSE)

---

<div align="center">

**Anvaya** — because your thoughts deserve better than a folder full of forgotten files.

[⬆ Back to top](#-anvaya)

</div>
