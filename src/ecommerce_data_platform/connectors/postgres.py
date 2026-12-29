from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from ecommerce_data_platform.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create and reuse the warehouse database engine."""

    settings = get_settings()

    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        connect_args={"connect_timeout": 5},
    )


def check_connection() -> dict[str, str]:
    """Verify that the warehouse is accessible."""

    engine = get_engine()

    with engine.connect() as connection:
        result = (
            connection.execute(
                text(
                    """
                SELECT
                    current_database() AS database,
                    current_user AS username,
                    version() AS version
                """
                )
            )
            .mappings()
            .one()
        )

        return dict(result)
