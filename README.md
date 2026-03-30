<div align="center">

# 🧠 Anvaya

**Your AI-Powered Second Brain**

*Open-source, self-hostable, lightweight. Your notes, thinking for you.*

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://python.org)
[![CI](https://img.shields.io/github/actions/workflow/status/anvaya-ai/anvaya/ci.yml?label=CI)](https://github.com/anvaya-ai/anvaya/actions)
[![codecov](https://img.shields.io/badge/coverage-80%25+-green.svg)]()

[Features](#features) · [Quick Start](#quick-start) · [Documentation](#documentation) · [Contributing](#contributing)

</div>

---

<!-- Screenshot placeholder -->
<!-- ![Anvaya Dashboard](docs/assets/screenshot.png) -->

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

### Docker (recommended)
```bash
docker compose up -d
# Open http://localhost:8080
```

### From source
```bash
git clone https://github.com/anvaya-ai/anvaya.git
cd anvaya
pip install -e .
anvaya
# Open http://localhost:8080
```

### Configure AI
Anvaya works with any LLM provider:

```yaml
# config.yaml
ai:
  provider: "ollama"       # Free, local — or "openai", "anthropic"
  model: "llama3.2"
  api_base: "http://localhost:11434"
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

- 🐛 [Report a bug](https://github.com/anvaya-ai/anvaya/issues/new?template=bug_report.yml)
- 💡 [Request a feature](https://github.com/anvaya-ai/anvaya/issues/new?template=feature_request.yml)
- 📖 [Improve docs](https://github.com/anvaya-ai/anvaya/issues?q=label%3Adocumentation)

## Security

See [SECURITY.md](SECURITY.md) for our security policy and how to report vulnerabilities.

## License

Apache 2.0 — see [LICENSE](LICENSE)

---

<div align="center">

**Anvaya** — because your thoughts deserve better than a folder full of forgotten files.

[⬆ Back to top](#-anvaya)

</div>
