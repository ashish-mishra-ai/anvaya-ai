.PHONY: help install dev test lint format type-check security build docker run clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install production dependencies
	pip install -e .

dev: ## Install development dependencies
	pip install -e ".[dev]"
	pre-commit install

test: ## Run tests with coverage (no fail-under; CI uses the same — see pytest in .github/workflows/ci.yml)
	pytest --cov=src --cov-report=term-missing

lint: ## Run linter
	ruff check src/ tests/

format: ## Format code
	ruff format src/ tests/

type-check: ## Run type checker
	mypy src/

security: ## Run security checks
	bandit -r src/ -ll
	pip-audit

build: ## Build frontend
	cd web && npm run build

docker: ## Build Docker image
	docker build -t anvaya:latest -f docker/Dockerfile .

run: ## Run development server
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8080

clean: ## Clean build artifacts
	rm -rf __pycache__ .pytest_cache .mypy_cache .ruff_cache
	rm -rf web/dist web/node_modules
	rm -rf dist *.egg-info
