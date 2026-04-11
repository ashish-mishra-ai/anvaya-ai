# AGENTS.md

## Cursor Cloud specific instructions

### Project overview

Anvaya is an AI-powered "second brain" knowledge management app. Python 3.12 + FastAPI backend, React 19 + TypeScript + Vite frontend. SQLite (embedded, zero-config) for storage. See `README.md` for full architecture.

### Running services

- **Backend**: `uvicorn src.main:app --reload --host 0.0.0.0 --port 8080` (or `make run`)
- **Frontend dev**: `cd web && npm run dev` — Vite dev server on port 5173, proxies `/api` to `:8080`
- Both must run concurrently for full dev experience. Backend also serves the built frontend from `web/dist/` if present.

### Lint / Test / Build

Commands are in the `Makefile`. Key ones:

| Task | Command |
|------|---------|
| Lint (Python) | `ruff check src/ tests/` |
| Format (Python) | `ruff format src/ tests/` |
| Type check | `mypy src/` |
| Tests | `pytest --cov=src --cov-report=term-missing` |
| Frontend lint | `cd web && npx eslint .` |
| Frontend build | `cd web && npm run build` |
| Security | `bandit -r src/ -ll && pip-audit` |

### Non-obvious notes

- The `--cov-fail-under=80` flag in `make test` will cause pytest to exit non-zero even if all tests pass, because current coverage is ~51%. Run without that flag (`pytest --cov=src --cov-report=term-missing`) to get a clean exit, or just use `pytest` if coverage reporting isn't needed.
- Tests mock LLM calls — no Ollama or API key needed for the test suite.
- The ONNX embedding model (`all-MiniLM-L6-v2`) auto-downloads on first backend startup to `./data/models/`. This takes a few seconds the first time.
- Frontend uses `package-lock.json` — use `npm ci` (not yarn/pnpm).
- No authentication is required by default (`auth.password` is empty in config). Set `ANVAYA_AUTH_PASSWORD` env var to enable.
- Data is stored in `./data/anvaya.db` (SQLite). Delete this file to reset state.
- LLM provider defaults to Ollama at `localhost:11434`. For cloud agent environments without Ollama, set `ANVAYA_AI_PROVIDER` and `ANVAYA_AI_API_KEY` environment variables, or just skip LLM-dependent features (chat/synthesis). Core CRUD and search work without an LLM.
