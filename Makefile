.PHONY: install format lint typecheck test test-all check up down seed

install:
	uv sync

format:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run mypy app tests scripts

test:
	uv run pytest -m "not semantic"

test-all:
	uv run pytest

check: lint typecheck test

up:
	docker compose up --build -d

down:
	docker compose down

seed:
	docker compose exec api python -m scripts.seed
