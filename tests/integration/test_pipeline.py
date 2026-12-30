from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from ecommerce_data_platform.connectors.postgres import get_engine
from ecommerce_data_platform.ingestion.entities import CUSTOMERS
from ecommerce_data_platform.ingestion.loader import RawLoader
from ecommerce_data_platform.ingestion.pipeline import ingest_entity


@pytest.mark.parametrize("fail_second_page", [False, True])
def test_pipeline_execution(
    fail_second_page: bool,
) -> None:

    engine = get_engine()
    loader = RawLoader()

    pipeline_name = f"test_pipeline_{uuid4().hex}"

    customer_id = 8_000_000_000_000_000_000 + uuid4().int % 1_000_000_000_000_000_000

    valid_customer = {
        "customer_id": customer_id,
        "name": "Pipeline Test Customer",
        "email": "pipeline-test@example.com",
        "country": "AT",
        "created_at": "2025-01-01T10:00:00Z",
        "updated_at": "2025-01-02T10:00:00Z",
    }

    invalid_customer = {
        **valid_customer,
        "customer_id": -1,
        "email": "invalid-email",
    }

    def handler(request: httpx.Request) -> httpx.Response:

        if request.url.params.get("cursor"):
            return httpx.Response(404)

        return httpx.Response(
            200,
            json={
                "items": [
                    valid_customer,
                    invalid_customer,
                ],
                "next_cursor": ("second-page" if fail_second_page else None),
            },
        )

    try:
        with httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://test",
        ) as client:
            if fail_second_page:
                with pytest.raises(httpx.HTTPStatusError):
                    ingest_entity(
                        client,
                        engine,
                        loader,
                        CUSTOMERS,
                        pipeline_name=pipeline_name,
                    )

            else:
                result = ingest_entity(
                    client,
                    engine,
                    loader,
                    CUSTOMERS,
                    pipeline_name=pipeline_name,
                )

                assert result.extracted == 2
                assert result.loaded == 1
                assert result.rejected == 1
                assert result.skipped == 0

        with engine.connect() as connection:
            run = (
                connection.execute(
                    text("""
                    SELECT *
                    FROM metadata.pipeline_runs
                    WHERE pipeline_name = :pipeline_name
                """),
                    {"pipeline_name": pipeline_name},
                )
                .mappings()
                .one()
            )

            expected_status = "failed" if fail_second_page else "success"

            assert run["status"] == expected_status
            assert run["records_extracted"] == 2
            assert run["records_loaded"] == 1
            assert run["records_rejected"] == 1
            assert run["finished_at"] is not None

            rejected = (
                connection.execute(
                    text("""
                    SELECT source_id, payload
                    FROM metadata.rejected_records
                    WHERE run_id = :run_id
                """),
                    {"run_id": run["run_id"]},
                )
                .mappings()
                .one()
            )

            assert rejected["source_id"] == "-1"
            assert rejected["payload"] == invalid_customer

            count = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM raw.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id},
            ).scalar_one()

            assert count == 1

    finally:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    DELETE FROM metadata.rejected_records
                    WHERE run_id IN (
                        SELECT run_id
                        FROM metadata.pipeline_runs
                        WHERE pipeline_name = :pipeline_name
                    )
                """),
                {"pipeline_name": pipeline_name},
            )

            connection.execute(
                text("""
                    DELETE FROM metadata.pipeline_runs
                    WHERE pipeline_name = :pipeline_name
                """),
                {"pipeline_name": pipeline_name},
            )

            connection.execute(
                text("""
                    DELETE FROM raw.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id},
            )
