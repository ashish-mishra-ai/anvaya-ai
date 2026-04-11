<!-- code-review-graph MCP tools -->
## MCP Tools: code-review-graph

**IMPORTANT: This project has a knowledge graph. ALWAYS use the
code-review-graph MCP tools BEFORE using Grep/Glob/Read to explore
the codebase.** The graph is faster, cheaper (fewer tokens), and gives
you structural context (callers, dependents, test coverage) that file
scanning cannot.

### When to use graph tools FIRST

- **Exploring code**: `semantic_search_nodes` or `query_graph` instead of Grep
- **Understanding impact**: `get_impact_radius` instead of manually tracing imports
- **Code review**: `detect_changes` + `get_review_context` instead of reading entire files
- **Finding relationships**: `query_graph` with callers_of/callees_of/imports_of/tests_for
- **Architecture questions**: `get_architecture_overview` + `list_communities`

Fall back to Grep/Glob/Read **only** when the graph doesn't cover what you need.

### Key Tools

| Tool | Use when |
|------|----------|
| `detect_changes` | Reviewing code changes — gives risk-scored analysis |
| `get_review_context` | Need source snippets for review — token-efficient |
| `get_impact_radius` | Understanding blast radius of a change |
| `get_affected_flows` | Finding which execution paths are impacted |
| `query_graph` | Tracing callers, callees, imports, tests, dependencies |
| `semantic_search_nodes` | Finding functions/classes by name or keyword |
| `get_architecture_overview` | Understanding high-level codebase structure |
| `refactor_tool` | Planning renames, finding dead code |

### Workflow

1. The graph auto-updates on file changes (via hooks).
2. Use `detect_changes` for code review.
3. Use `get_affected_flows` to understand impact.
4. Use `query_graph` pattern="tests_for" to check coverage.

---

## Cursor Cloud (and similar remote dev environments)

### Project overview

Anvaya is an AI-powered “second brain” app: Python 3.12 + FastAPI backend, React 19 + TypeScript + Vite frontend, SQLite embedded storage. See `README.md` for architecture.

### Running services

- **Backend**: `uvicorn src.main:app --reload --host 0.0.0.0 --port 8080` or `make run`
- **Frontend dev**: `cd web && npm run dev` — Vite on port 5173; proxy `/api` to `:8080` if configured
- With a production build in `web/dist/`, the backend can serve the SPA from the same process

### Lint / test / build

Prefer **`make test`**, **`make lint`**, **`make type-check`** when available. Otherwise:

| Task | Command |
|------|---------|
| Lint (Python) | `ruff check src/ tests/` |
| Format (Python) | `ruff format src/ tests/` |
| Type check | `mypy src/` |
| Tests | `pytest` (see `Makefile` for coverage options) |
| Frontend lint | `cd web && npx eslint .` |
| Frontend build | `cd web && npm run build` |

### Notes

- Tests mock LLM calls — no Ollama or API key required for the default test suite.
- ONNX embeddings (`all-MiniLM-L6-v2`) may download into `./data/models/` on first backend start.
- Use **`npm ci`** with `package-lock.json` (not yarn/pnpm) for reproducible frontend installs.
- Default config has **no password** (`auth.password` empty); set **`ANVAYA_AUTH_PASSWORD`** to require login.
- Data lives in **`./data/anvaya.db`** — delete to reset.
- Default LLM is **Ollama** at `localhost:11434`. In environments without Ollama, set provider/API env vars or rely on non-chat features.
