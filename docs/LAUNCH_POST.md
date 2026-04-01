# 🧠 Introducing Anvaya — The Open-Source AI Second Brain

**Your notes, thinking for you.**

---

Hey everyone 👋

I'm excited to share **Anvaya** (अन्वय — Sanskrit for "connection, logical sequence") — an open-source, self-hostable AI second brain that doesn't just store your notes, it **thinks with you**.

## Why I Built This

I was spending $50+/month across Notion, Reflect, and Otter.ai — and my knowledge was still scattered across 5 tools. None of them:
- Connected ideas automatically
- Prepared me before meetings
- Caught when I contradicted myself
- Generated my weekly updates
- Ran locally on my machine

So I built the tool I wanted.

## What Makes Anvaya Different

| | Anvaya | Notion AI | Obsidian | Khoj | Reflect |
|--|--------|-----------|----------|------|---------|
| **AI-native** | ✅ | Bolted-on | Plugins | ✅ | Partial |
| **Self-hosted** | ✅ | ❌ | N/A | ✅ | ❌ |
| **Open source** | ✅ Apache 2.0 | ❌ | ❌ | ✅ | ❌ |
| **Auto-linking** | ✅ Semantic | ❌ | Manual | ❌ | ✅ |
| **Meeting intelligence** | ✅ Bot-free | ✅ | ❌ | ❌ | ❌ |
| **Morning briefs** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Contradiction detection** | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Offline AI** | ✅ Ollama+ONNX | ❌ | ❌ | Partial | ❌ |
| **Lightweight** | ✅ <200MB RAM | N/A | ✅ | ❌ | N/A |
| **Free** | ✅ Forever | $10/seat/mo | Freemium | ✅ | $10/mo |

## Key Features

### 🔗 Auto-Linking
Every note is automatically connected to related notes using semantic understanding — not just keywords. "That debugging session from last month is related to today's architecture review."

### 🧵 Thinking Threads
Track how your ideas evolve over time. Like `git log` for your brain — v1: skeptical → v2: exploring → v3: committed.

### 📋 Meeting Intelligence (No Bots!)
Extracts action items, decisions, and people from meeting notes. Pre-meeting prep auto-surfaces previous context.

### 🔮 Proactive Intelligence
- **Morning Brief**: daily AI summary of what needs your attention
- **Contradiction Detection**: "Your March decision conflicts with today's proposal"
- **Blind Spot Detection**: "You've mentioned tech debt 8 times but have no action plan"

### 🕸️ Knowledge Graph
Beautiful interactive visualization of how all your thoughts connect.

### 💬 AI Chat (RAG)
Ask questions about your notes in natural language. Grounded answers with source citations.

### 🎨 Communication Style Learning
AI learns YOUR writing voice and generates summaries/emails that sound like you, not a robot.

### ⚡ Instant Synthesis
Select any notes → generate executive summary, blog post, decision doc, presentation outline, or action plan.

### 📊 Temporal Knowledge Decay
Old information automatically fades in relevance. Your brain stays fresh.

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLite (FTS5 + vector search)
- **Frontend**: React 19, TypeScript, Tailwind CSS (dark theme)
- **AI**: LiteLLM (any provider — Ollama, OpenAI, Anthropic, Bedrock)
- **Embeddings**: ONNX Runtime, 30MB, CPU-only, fully offline
- **Security**: CodeQL, Semgrep, Bandit, Trivy, cosign-signed containers, SBOM on every release

## Quick Start

```bash
# Docker (easiest)
docker compose up -d
# Open http://localhost:8080

# From source
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai
pip install -e .
anvaya
```

Configure any AI provider:
```yaml
# config.yaml
ai:
  provider: "ollama"    # Free, local — or "openai", "anthropic"
  model: "llama3.2"
```

## Numbers

- **63 API endpoints**
- **7,200+ lines** of Python backend
- **2,500+ lines** of React frontend
- **<200MB RAM** idle
- **Starts in 3 seconds**
- **30MB** embedding model (CPU-only, offline)
- **13-job CI pipeline** (SAST, SCA, container scanning, SBOM)
- **Apache 2.0** — free forever

## What's Next

- [ ] Plugin ecosystem (community extensions)
- [ ] Cross-tool federation (connect Obsidian, Notion, Google Docs)
- [ ] Browser extension
- [ ] Google Calendar integration for pre-meeting prep
- [ ] Mobile PWA
- [ ] Voice capture with Whisper

## Contributing

This is day 1. The codebase is clean, well-documented, and ready for contributors.

- 🐛 [Report bugs](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=bug_report.yml)
- 💡 [Request features](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=feature_request.yml)
- 📖 [Contributing guide](CONTRIBUTING.md)
- 🔒 [Security policy](SECURITY.md)

---

**Star ⭐ if this resonates. Fork 🍴 if you want to build with us.**

Built with frustration, caffeine, and the belief that your thoughts deserve better than a folder full of forgotten files.

— [Ashish Kumar Mishra](https://github.com/ashish-mishra-ai)
