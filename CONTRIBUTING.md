# Contributing to Anvaya

Thank you for your interest in contributing! This guide will help you get started.

## Development Setup

### Prerequisites
- Python 3.12+
- Node.js 20+
- Git

### Setup

```bash
# Clone the repo
git clone https://github.com/ashish-mishra-ai/anvaya-ai.git
cd anvaya-ai

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Install with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Install frontend dependencies
cd web && npm install && cd ..
```

### Running Locally

```bash
# Backend (auto-reload)
make run
# or: uvicorn src.main:app --reload --host 0.0.0.0 --port 8080

# Frontend (dev server with hot reload)
cd web && npm run dev
```

## Code Quality

We use automated tools to maintain code quality:

| Tool | Purpose | Command |
|------|---------|---------|
| **Ruff** | Linting + formatting | `make lint` / `make format` |
| **mypy** | Type checking | `make type-check` |
| **Bandit** | Security scanning | `make security` |
| **pytest** | Testing + coverage report | `make test` |

All checks run automatically via pre-commit hooks and CI.

## Commit Conventions

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add weekly digest email notification
fix: correct FTS5 trigger for note updates
docs: update API reference
refactor: simplify embedding pipeline
test: add search edge case tests
chore: update dependencies
```

## Pull Request Process

1. Fork the repo and create a feature branch from `main`
2. Make your changes with tests
3. Ensure all checks pass: `make lint test type-check security`
4. Write a clear PR description using the template
5. Request review from maintainers

### PR Checklist
- [ ] Tests pass (`make test`)
- [ ] Linting passes (`make lint`)
- [ ] Type checking passes (`make type-check`)
- [ ] Security scan passes (`make security`)
- [ ] Documentation updated (if applicable)
- [ ] CHANGELOG.md updated

## Architecture Overview

```
src/
├── main.py          # FastAPI app entry point
├── api/             # Route handlers (notes, search, ai, graph, etc.)
├── ai/              # AI pipeline (embeddings, linking, tagging, chat, synthesis)
├── utils/           # Shared utilities (vector math)
├── config.py        # Configuration loader
├── database.py      # SQLite setup and migrations
├── models.py        # Pydantic models
└── auth.py          # JWT authentication

web/src/
├── pages/           # Route pages
├── components/      # Reusable UI components
├── hooks/           # Custom React hooks
├── api/             # API client
└── types/           # TypeScript interfaces
```

## Reporting Issues

- 🐛 [Bug Report](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=bug_report.yml)
- 💡 [Feature Request](https://github.com/ashish-mishra-ai/anvaya-ai/issues/new?template=feature_request.yml)

## Code of Conduct

This project follows the [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating, you agree to abide by its terms.

## License

By contributing, you agree that your contributions will be licensed under the Apache 2.0 License.
