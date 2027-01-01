from datetime import UTC, datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT_DIR = "/opt/project"
PYTHON = f"{PROJECT_DIR}/.venv/bin/python"
DBT = f"{PROJECT_DIR}/.venv/bin/dbt"

DEFAULT_ARGS = {
    "owner": "data_engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=1),
    "retry_exponential_backoff": True,
    "execution_timeout": timedelta(minutes=20),
}


with DAG(
    dag_id="ecommerce_pipeline",
    description=("Incremental e-commerce ingestion and dbt transformations"),
    start_date=datetime(2025, 1, 1, tzinfo=UTC),
    schedule="0 * * * *",
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["ecommerce", "ingestion", "dbt", "elt"],
) as dag:
    check_source_api = BashOperator(
        task_id="check_source_api",
        cwd=PROJECT_DIR,
        bash_command=(
            f"{PYTHON} -c '"
            "import os, httpx; "
            'url = os.environ["SOURCE_API_URL"]; '
            'response = httpx.get(url + "/health", timeout=10); '
            "response.raise_for_status(); "
            "print(response.json())'"
        ),
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    ingest_incremental = BashOperator(
        task_id="ingest_incremental",
        cwd=PROJECT_DIR,
        bash_command=(
            f"{PYTHON} scripts/run_ingestion.py "
            "--page-size 100 "
            "--lookback-minutes 5 "
            "--fail-on-rejected"
        ),
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        cwd=PROJECT_DIR,
        bash_command=(
            f"{DBT} build --project-dir dbt_project --profiles-dir dbt_project"
        ),
        do_xcom_push=False,
        skip_on_exit_code=None,
    )

    check_source_api >> ingest_incremental >> dbt_build
