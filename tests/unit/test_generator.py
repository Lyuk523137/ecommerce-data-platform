from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine

from ecommerce_data_platform.source_api.database import (
    create_source_engine,
)
from ecommerce_data_platform.source_api.generator import (
    SeedConfig,
    seed_database,
)


@pytest.fixture
def source_engine(
    tmp_path: Path,
) -> Iterator[Engine]:
    database_path = tmp_path / "test_source.db"

    engine = create_source_engine(database_path)

    try:
        yield engine

    finally:
        engine.dispose()


def test_seed_counts(
    source_engine: Engine,
) -> None:
    result = seed_database(
        source_engine,
        SeedConfig(
            customers=10,
            products=5,
            orders=20,
            batch_size=7,
        ),
    )

    assert result["customers"] == 10
    assert result["products"] == 5
    assert result["orders"] == 20
    assert result["payments"] == 20

    assert 20 <= result["order_items"] <= 100

    with source_engine.connect() as connection:
        for table_name, expected_count in result.items():
            actual_count = connection.execute(
                text(f"SELECT COUNT(*) FROM {table_name}")
            ).scalar_one()

            assert actual_count == expected_count


def test_referential_integrity(
    source_engine: Engine,
) -> None:
    seed_database(
        source_engine,
        SeedConfig(
            customers=10,
            products=5,
            orders=20,
        ),
    )

    with source_engine.connect() as connection:
        violations = connection.execute(text("PRAGMA foreign_key_check")).all()

    assert violations == []


def test_order_totals_and_payments(
    source_engine: Engine,
) -> None:
    seed_database(
        source_engine,
        SeedConfig(
            customers=10,
            products=5,
            orders=20,
        ),
    )

    with source_engine.connect() as connection:
        invalid_orders = connection.execute(
            text("""
                SELECT o.order_id
                FROM orders AS o
                LEFT JOIN order_items AS oi
                    ON o.order_id = oi.order_id
                GROUP BY o.order_id, o.total_cents
                HAVING COUNT(oi.order_item_id) = 0
                    OR o.total_cents != SUM(
                        oi.quantity * oi.unit_price_cents
                    )
            """)
        ).all()

        invalid_payments = connection.execute(
            text("""
                SELECT p.payment_id
                FROM payments AS p
                JOIN orders AS o
                    ON p.order_id = o.order_id
                WHERE p.amount_cents != o.total_cents
            """)
        ).all()

    assert invalid_orders == []
    assert invalid_payments == []


def test_reproducibility_and_reset(
    source_engine: Engine,
) -> None:
    config = SeedConfig(
        customers=10,
        products=5,
        orders=20,
        seed=42,
    )

    first_result = seed_database(
        source_engine,
        config,
    )

    with source_engine.connect() as connection:
        first_orders = connection.execute(
            text("""
                SELECT *
                FROM orders
                ORDER BY order_id
            """)
        ).all()

    with pytest.raises(
        ValueError,
        match="already contains data",
    ):
        seed_database(
            source_engine,
            config,
        )

    second_result = seed_database(
        source_engine,
        config,
        reset=True,
    )

    with source_engine.connect() as connection:
        second_orders = connection.execute(
            text("""
                SELECT *
                FROM orders
                ORDER BY order_id
            """)
        ).all()

    assert first_result == second_result
    assert first_orders == second_orders
