from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import text

from ecommerce_data_platform.connectors.postgres import get_engine
from ecommerce_data_platform.ingestion.entities import CUSTOMERS
from ecommerce_data_platform.ingestion.loader import RawLoader


def test_loader_upsert_lifecycle() -> None:

    engine = get_engine()
    loader = RawLoader()

    customer_id = 8_000_000_000_000_000_000 + uuid4().int % 1_000_000_000_000_000_000

    timestamp = datetime(2025, 1, 1, tzinfo=UTC)

    customer = {
        "customer_id": customer_id,
        "name": "Integration Test Customer",
        "email": "loader-test@example.com",
        "country": "AT",
        "created_at": timestamp,
        "updated_at": timestamp,
    }

    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            initial = loader.load_page(
                connection,
                CUSTOMERS,
                [customer],
            )

            assert initial.records_loaded == 1

            repeated = loader.load_page(
                connection,
                CUSTOMERS,
                [customer],
            )

            assert repeated.records_loaded == 0
            assert repeated.records_skipped == 1

            newer_customer = {
                **customer,
                "country": "DE",
                "updated_at": timestamp + timedelta(days=1),
            }

            updated = loader.load_page(
                connection,
                CUSTOMERS,
                [newer_customer],
            )

            assert updated.records_loaded == 1

            outdated = loader.load_page(
                connection,
                CUSTOMERS,
                [customer],
            )

            assert outdated.records_loaded == 0
            assert outdated.records_skipped == 1

            country = connection.execute(
                text("""
                    SELECT country
                    FROM raw.customers
                    WHERE customer_id = :customer_id
                """),
                {"customer_id": customer_id},
            ).scalar_one()

            assert country == "DE"

        finally:
            transaction.rollback()

    with engine.connect() as connection:
        count = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM raw.customers
                WHERE customer_id = :customer_id
            """),
            {"customer_id": customer_id},
        ).scalar_one()

    assert count == 0
