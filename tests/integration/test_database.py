from sqlalchemy import text

from ecommerce_data_platform.connectors.postgres import (
    get_engine,
)


def test_database_connection() -> None:
    with get_engine().connect() as connection:
        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

    assert result == 1


def test_required_schemas_exist() -> None:
    expected_schemas = {
        "raw",
        "staging",
        "intermediate",
        "marts",
        "metadata",
    }

    with get_engine().connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT schema_name
                FROM information_schema.schemata
                """
            )
        )

        actual_schemas = set(result.scalars().all())

    assert expected_schemas.issubset(actual_schemas)


def test_pipeline_metadata_table_exists() -> None:
    with get_engine().connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT to_regclass(
                    'metadata.pipeline_runs'
                )
                """
            )
        ).scalar_one()

    assert result is not None