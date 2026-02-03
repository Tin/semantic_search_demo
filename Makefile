.PHONY: help install dev lint format test check demo search clean

help:
	@echo "Movie Semantic Search - Makefile Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make install          Install dependencies with uv"
	@echo "  make dev              Install dev dependencies"
	@echo ""
	@echo "Development:"
	@echo "  make lint             Lint code with ruff"
	@echo "  make lint-fix         Lint and fix issues with ruff"
	@echo "  make format           Format code with black"
	@echo "  make test             Run tests with pytest"
	@echo "  make check            Lint, format, and test"
	@echo ""
	@echo "Running:"
	@echo "  make demo             Run interactive demo"
	@echo "  make search Q=<query> Search for movies (e.g., Q=\"sci-fi\")"
	@echo "  make setup-db         Setup database with CSV data"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean            Remove __pycache__ and .pytest_cache"
	@echo "  make clean-db         Remove database file (will recreate on setup)"
	@echo ""
	@echo "Note: This project uses 'uv' for Python package management."
	@echo "If you don't have uv installed, visit: https://docs.astral.sh/uv/"

install:
	uv sync

dev:
	uv sync --all-extras

lint:
	uv run ruff check .

lint-fix:
	uv run ruff check --fix .

format:
	uv run black .

test:
	uv run pytest -v

test-cov:
	uv run pytest -v --cov=. --cov-report=html

check: lint format test
	@echo "✓ All checks passed!"

demo:
	uv run python search.py demo

search:
	@if [ -z "$(Q)" ]; then \
		echo "Usage: make search Q=\"your search query\""; \
		echo "Example: make search Q=\"sci-fi adventure\""; \
	else \
		uv run python search.py $(Q); \
	fi

setup-db:
	uv run python insert_data.py

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name '*.pyc' -delete
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleaned up cache files"

clean-db:
	rm -f sentences.db
	@echo "✓ Removed database file"

.DEFAULT_GOAL := help
