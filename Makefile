.PHONY: setup up down restart logs status db check test lint format

setup:
	test -f .env || cp .env.example .env
	uv sync --locked

up:
	docker compose up -d warehouse

down:
	docker compose down

restart:
	docker compose restart warehouse

logs:
	docker compose logs -f warehouse

status:
	docker compose ps

db:
	docker compose exec warehouse psql -U ecommerce_user -d ecommerce

check:
	uv run python scripts/check_database.py

test:
	uv run pytest -v

lint:
	uv run ruff check .

format:
	uv run ruff format .

.PHONY: seed seed-large seed-reset test-generator

seed:
	uv run python scripts/seed_source.py

seed-large:
	uv run python scripts/seed_source.py --customers 10000 --products 1000 --orders 100000 --reset

seed-reset:
	uv run python scripts/seed_source.py --reset

test-generator:
	uv run pytest tests/unit/test_generator.py -v

fix:
	uv run ruff check . --fix
	uv run ruff format .

.PHONY: api test-api

api:
	uv run uvicorn ecommerce_data_platform.source_api.main:app --reload --host 127.0.0.1 --port 8000

test-api:
	uv run pytest tests/unit/test_source_api.py -v