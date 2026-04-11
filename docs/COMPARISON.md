# Product comparison

This file is **tracked in git** (exception in `.gitignore`), so links from the repo [README](https://github.com/ashish-mishra-ai/anvaya-ai/blob/main/README.md) resolve on GitHub.

High-level feature comparison with common note-taking and AI tools. See the [README](../README.md) for Anvaya’s positioning and quick start.

| Feature | Anvaya | Obsidian + AI | Mem | Notion AI | Reflect |
|---------|--------|--------------|-----|-----------|---------|
| Hybrid BM25 + dense + rerank | ✅ FTS5 + sqlite-vec + FlashRank | plugins vary | ❌ | ❌ | ❌ |
| Graph-aware RAG | ✅ 2-hop traversal | ❌ flat search | ❌ | ❌ | ❌ |
| CRAG / retrieval confidence | ✅ chat + API fields | ❌ | ❌ | ❌ | ❌ |
| MCP (agents & IDEs) | ✅ `anvaya-mcp` | ❌ | ❌ | ❌ | ❌ |
| Messaging bridge (self-host) | ✅ Telegram / Discord | ❌ | ❌ | ❌ | ❌ |
| Entity extraction | ✅ auto, 5 types | ❌ manual tags | partial | ❌ | ❌ |
| Community detection | ✅ label propagation | ❌ | ❌ | ❌ | ❌ |
| Spreading activation | ✅ cognitive model | ❌ | ❌ | ❌ | ❌ |
| Compounding intelligence | ✅ auto-saved insights | ❌ | ❌ | ❌ | ❌ |
| Self-hostable | ✅ Docker / bare metal | ✅ desktop app | ❌ SaaS | ❌ SaaS | ❌ SaaS |
| Local LLM support | ✅ Ollama default | plugin | ❌ | ❌ | ❌ |
| Open source | ✅ Apache 2.0 | ❌ proprietary | ❌ | ❌ | ❌ |
| Runs without internet | ✅ fully offline | ✅ (no AI) | ❌ | ❌ | ❌ |
| Install size | < 100 MB | ~ 400 MB | N/A | N/A | N/A |
