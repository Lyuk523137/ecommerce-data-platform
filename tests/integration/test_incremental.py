from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from ecommerce_data_platform.connectors.postgres import get_engine
from ecommerce_data_platform.ingestion.entities import CUSTOMERS
from ecommerce_data_platform.ingestion.loader import RawLoader
from ecommerce_data_platform.ingestion.metadata import get_watermark
from ecommerce_data_platform.ingestion.pipeline import ingest_incremental


@pytest.mark.parametrize(
    "mode",
    ["success", "rejected", "failed"],
)
def test_incremental_watermark(mode: str) -> None:

    engine = get_engine()
    loader = RawLoader()

    test_name = f"incremental_test_{uuid4().hex}"

    customer_id = 8_000_000_000_000_000_000 + uuid4().int % 1_000_000_000_000_000_000

    first_cutoff = datetime(2025, 2, 1, tzinfo=UTC)

    second_cutoff = first_cutoff + timedelta(days=1)

    customer = {
        "customer_id": customer_id,
        "name": "Incremental Test Customer",
        "email": "incremental-test@example.com",
        "country": "AT",
        "created_at": "2025-01-01T10:00:00Z",
        "updated_at": "2025-01-01T10:00:00Z",
    }

    def handler(request: httpx.Request) -> httpx.Response:

        params = request.url.params

        if "updated_since" not in params:
            assert datetime.fromisoformat(params["updated_before"]) == first_cutoff

            return httpx.Response(
                200,
                json={
                    "items": [customer],
                    "next_cursor": None,
                },
            )

        assert datetime.fromisoformat(
            params["updated_since"]
        ) == first_cutoff - timedelta(minutes=5)

        assert datetime.fromisoformat(params["updated_before"]) == second_cutoff

        if mode == "failed":
            return httpx.Response(404)

        updated_customer = {
            **customer,
            "country": ("invalid" if mode == "rejected" else "DE"),
            "updated_at": (first_cutoff + timedelta(hours=1)).isoformat(),
        }

        return httpx.Response(
            200,
            json={
                "items": [updated_customer],
                "next_cursor": None,
            },
        )

    try:
        with httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://test",
        ) as client:
            initial = ingest_incremental(
                client,
                engine,
                loader,
                CUSTOMERS,
                cutoff=first_cutoff,
                pipeline_name=test_name,
                checkpoint_source=test_name,
            )

            assert initial.loaded == 1

            assert get_watermark(engine, test_name) == first_cutoff

            if mode == "failed":
                with pytest.raises(httpx.HTTPStatusError):
                    ingest_incremental(
                        client,
                        engine,
                        loader,
                        CUSTOMERS,
                        cutoff=second_cutoff,
                        pipeline_name=test_name,
                        checkpoint_source=test_name,
                    )

            else:
                result = ingest_incremental(
                    client,
                    engine,
                    loader,
                    CUSTOMERS,
                    cutoff=second_cutoff,
                    pipeline_name=test_name,
                    checkpoint_source=test_name,
                )

                if mode == "success":
                    assert result.loaded == 1
                    assert result.rejected == 0
                else:
                    assert result.loaded == 0
                    assert result.rejected == 1

        expected_watermark = second_cutoff if mode == "success" else first_cutoff

        assert get_watermark(engine, test_name) == expected_watermark

        with engine.connect() as connection:
            country = connection.execute(
                text("""
                    SELECT country
                    FROM raw.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id},
            ).scalar_one()

        assert country == ("DE" if mode == "success" else "AT")

    finally:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    DELETE FROM metadata.rejected_records
                    WHERE run_id IN (
                        SELECT run_id
                        FROM metadata.pipeline_runs
                        WHERE pipeline_name = :name
                    )
                """),
                {"name": test_name},
            )

            connection.execute(
                text("""
                    DELETE FROM metadata.pipeline_runs
                    WHERE pipeline_name = :name
                """),
                {"name": test_name},
            )

            connection.execute(
                text("""
                    DELETE FROM metadata.ingestion_watermarks
                    WHERE source_name = :name
                """),
                {"name": test_name},
            )

            connection.execute(
                text("""
                    DELETE FROM raw.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id},
            )
