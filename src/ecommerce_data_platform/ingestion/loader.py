from dataclasses import dataclass
from typing import Any

import structlog
from sqlalchemy import MetaData, Table, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Connection

from ecommerce_data_platform.ingestion.entities import (
    ENTITIES,
    EntityConfig,
)

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class LoadResult:
    records_received: int
    records_loaded: int
    records_skipped: int


class RawLoader:
    """Load validated source records into PostgreSQL."""

    def __init__(self) -> None:
        self.metadata = MetaData()

    def get_table(
        self,
        connection: Connection,
        entity: EntityConfig,
    ) -> Table:

        return Table(
            entity.table_name,
            self.metadata,
            schema="raw",
            autoload_with=connection,
        )

    def load_page(
        self,
        connection: Connection,
        entity: EntityConfig,
        records: list[dict[str, Any]],
    ) -> LoadResult:

        if ENTITIES.get(entity.name) != entity:
            raise ValueError(f"Unknown entity: {entity.name}")

        if not records:
            return LoadResult(
                records_received=0,
                records_loaded=0,
                records_skipped=0,
            )

        if len(records) > 500:
            raise ValueError("A loading batch cannot exceed 500 records.")

        table = self.get_table(
            connection,
            entity,
        )

        rows = [
            {column: record[column] for column in entity.columns} for record in records
        ]

        identifiers = [row[entity.primary_key] for row in rows]

        if len(identifiers) != len(set(identifiers)):
            raise ValueError("Duplicate primary keys detected in batch.")

        statement = insert(table).values(rows)

        update_columns = {
            column: statement.excluded[column]
            for column in entity.columns
            if column != entity.primary_key
        }

        update_columns["ingested_at"] = func.now()

        statement = statement.on_conflict_do_update(
            index_elements=[table.c[entity.primary_key]],
            set_=update_columns,
            where=(statement.excluded.updated_at > table.c.updated_at),
        ).returning(table.c[entity.primary_key])

        affected_ids = connection.execute(statement).scalars().all()

        records_loaded = len(affected_ids)

        result = LoadResult(
            records_received=len(records),
            records_loaded=records_loaded,
            records_skipped=(len(records) - records_loaded),
        )

        logger.info(
            "page_loaded",
            entity=entity.name,
            table=f"raw.{entity.table_name}",
            records_received=result.records_received,
            records_loaded=result.records_loaded,
            records_skipped=result.records_skipped,
        )

        return result
