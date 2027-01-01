FROM apache/airflow:3.4.1-python3.12

USER root

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

RUN mkdir -p /opt/project \
    && chown -R airflow:0 /opt/project

USER airflow

WORKDIR /opt/project

ENV UV_PROJECT_ENVIRONMENT=/opt/project/.venv
ENV UV_PYTHON_DOWNLOADS=0
ENV UV_LINK_MODE=copy

COPY --chown=airflow:0 pyproject.toml uv.lock README.md ./

COPY --chown=airflow:0 src/ ./src/
COPY --chown=airflow:0 scripts/ ./scripts/
COPY --chown=airflow:0 dbt_project/ ./dbt_project/

RUN uv sync --locked --no-dev --no-editable --python 3.12