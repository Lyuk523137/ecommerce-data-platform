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
