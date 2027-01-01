# E-commerce Data Platform

An end-to-end Data Engineering portfolio project focused on reliable data ingestion, transformation, orchestration, dimensional modeling, and analytics.

## Objective

Build a reproducible data platform that ingests synthetic e-commerce data from REST APIs, processes it through automated pipelines, and delivers business-ready analytical datasets.

## Technology Stack

- Python 3.12
- uv
- PostgreSQL 17
- Docker & Docker Compose
- SQLAlchemy & psycopg
- FastAPI
- Apache Airflow
- dbt Core
- Streamlit
- pytest
- GitHub Actions

## Development Roadmap

- [x] Python project scaffolding
- [x] Dependency management with uv
- [x] Docker Compose infrastructure
- [x] PostgreSQL warehouse initialization
- [x] Database schemas and metadata tables
- [x] DBeaver database connectivity
- [x] Python database connectivity
- [x] Integration testing
- [x] Synthetic data generation
- [x] REST API source system
- [x] Incremental data ingestion
- [x] dbt transformations
- [x] Apache Airflow orchestration
- [ ] Data quality and observability
- [ ] Analytics dashboard
- [ ] CI/CD and benchmarking

## Data Architecture

| Schema | Purpose |
|---|---|
| raw | Original source data |
| staging | Cleaned and standardized data |
| intermediate | Reusable business transformations |
| marts | Analytical models and business metrics |
| metadata | Pipeline execution logs and ingestion checkpoints |

## Getting Started

Prerequisites: Docker Desktop, Git and uv.

```bash
cp .env.example .env
uv sync --locked
docker compose up -d warehouse
docker compose ps
```

## Data Privacy

This is an independent personal portfolio project using synthetic or publicly available data.

## Author

Liubomyr Marchenko — Data Engineer

[LinkedIn](https://www.linkedin.com/in/liubomyr-marchenko/)

## Data Ingestion

The platform implements a configuration-driven ingestion pipeline
that extracts data from a FastAPI source system and loads it into
PostgreSQL.

### Features

- HTTP extraction with cursor-based pagination
- Automatic retries with exponential backoff
- Strict Pydantic validation
- Transactional batch loading
- Idempotent PostgreSQL upserts
- Protection against outdated source records
- Pipeline execution tracking
- Invalid record quarantine
- Structured logging
- Automated unit and integration testing

### Run the pipeline

    make up
    make migrate

Start the source API in a separate terminal:

    make api

Run ingestion:

    make ingest

Run automated tests:

    make test

## Analytical Data Warehouse

The transformation layer is implemented using dbt Core
and PostgreSQL.

Architecture:

- Raw: Python-managed source records
- Staging: standardized source models
- Intermediate: reusable business transformations
- Marts: dimensional models and daily sales aggregations

Features:

- Configuration-driven SQL transformations
- Automated dependency resolution
- Shared analytical dimensions
- Order, order item and payment fact tables
- Referential integrity tests
- Financial reconciliation tests
- Generated documentation and data lineage

Build and test the warehouse:

    make dbt-build

Generate documentation:

    make dbt-docs
    make dbt-serve

## Apache Airflow Orchestration

The platform uses Apache Airflow with LocalExecutor
to orchestrate incremental ingestion and dbt transformations.

Features:

- Hourly scheduled DAG execution
- Source API health checks
- Persistent ingestion watermarks
- Automatic task retries
- Task dependency management
- dbt transformation and data quality tests
- Independent Airflow metadata database
- Docker-based infrastructure

Start the platform:

    make airflow-up

Airflow dashboard:

    http://localhost:8080