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

.PHONY: test-validator

test-validator:
	uv run pytest tests/unit/test_validator.py -v

.PHONY: migrate

migrate:
	docker compose exec -T warehouse psql -U ecommerce_user -d ecommerce -v ON_ERROR_STOP=1 < database/migrations/001_create_raw_tables.sql

.PHONY: ingest ingest-customers ingest-orders test-ingestion

ingest:
	uv run python scripts/run_ingestion.py

ingest-customers:
	uv run python scripts/run_ingestion.py --entity customers

ingest-orders:
	uv run python scripts/run_ingestion.py --entity orders

test-ingestion:
	uv run pytest tests/integration/test_loader.py tests/integration/test_pipeline.py -v

.PHONY: ingest-full update-source test-incremental

ingest-full:
	uv run python scripts/run_ingestion.py --full

update-source:
	uv run python scripts/update_source.py

test-incremental:
	uv run pytest tests/integration/test_incremental.py -v

.PHONY: dbt-debug dbt-run dbt-test dbt-build dbt-docs dbt-serve

dbt-debug:
	uv run --env-file .env dbt debug --project-dir dbt_project --profiles-dir dbt_project

dbt-run:
	uv run --env-file .env dbt run --project-dir dbt_project --profiles-dir dbt_project

dbt-test:
	uv run --env-file .env dbt test --project-dir dbt_project --profiles-dir dbt_project

dbt-build:
	uv run --env-file .env dbt build --project-dir dbt_project --profiles-dir dbt_project

dbt-docs:
	uv run --env-file .env dbt docs generate --project-dir dbt_project --profiles-dir dbt_project

dbt-serve:
	uv run --env-file .env dbt docs serve --project-dir dbt_project --profiles-dir dbt_project --host 127.0.0.1 --port 8081

AIRFLOW_COMPOSE = docker compose -f docker-compose.yml -f docker-compose.airflow.yml

.PHONY: airflow-up airflow-down airflow-logs airflow-status airflow-password airflow-dags

airflow-up:
	$(AIRFLOW_COMPOSE) build airflow
	$(AIRFLOW_COMPOSE) up -d --no-build airflow source-api

airflow-down:
	$(AIRFLOW_COMPOSE) stop airflow airflow-db source-api

airflow-logs:
	$(AIRFLOW_COMPOSE) logs -f airflow

airflow-status:
	$(AIRFLOW_COMPOSE) ps

airflow-password:
	$(AIRFLOW_COMPOSE) exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated

airflow-dags:
	$(AIRFLOW_COMPOSE) exec airflow airflow dags list