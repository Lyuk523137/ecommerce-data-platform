from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, Engine

from ecommerce_data_platform.ingestion.entities import EntityConfig
from ecommerce_data_platform.ingestion.validator import RejectedRecord


def start_run(
    engine: Engine,
    entity: EntityConfig,
    pipeline_name: str,
) -> UUID:

    run_id = uuid4()

    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO metadata.pipeline_runs (
                    run_id,
                    pipeline_name,
                    source_name,
                    status
                )
                VALUES (
                    :run_id,
                    :pipeline_name,
                    :source_name,
                    'running'
                )
            """),
            {
                "run_id": run_id,
                "pipeline_name": pipeline_name,
                "source_name": f"ecommerce_api.{entity.name}",
            },
        )

    return run_id


def save_rejected_records(
    connection: Connection,
    run_id: UUID,
    entity: EntityConfig,
    records: list[RejectedRecord],
) -> None:

    if not records:
        return

    statement = text("""
        INSERT INTO metadata.rejected_records (
            run_id,
            source_name,
            source_id,
            payload,
            rejection_reason
        )
        VALUES (
            :run_id,
            :source_name,
            :source_id,
            :payload,
            :rejection_reason
        )
    """).bindparams(bindparam("payload", type_=JSONB))

    connection.execute(
        statement,
        [
            {
                "run_id": run_id,
                "source_name": f"ecommerce_api.{entity.name}",
                "source_id": record.source_id,
                "payload": record.payload,
                "rejection_reason": record.reason,
            }
            for record in records
        ],
    )


def update_run_counts(
    connection: Connection,
    run_id: UUID,
    extracted: int,
    loaded: int,
    rejected: int,
) -> None:

    connection.execute(
        text("""
            UPDATE metadata.pipeline_runs
            SET
                records_extracted = records_extracted + :extracted,
                records_loaded = records_loaded + :loaded,
                records_rejected = records_rejected + :rejected
            WHERE run_id = :run_id
        """),
        {
            "run_id": run_id,
            "extracted": extracted,
            "loaded": loaded,
            "rejected": rejected,
        },
    )


def finish_run(
    engine: Engine,
    run_id: UUID,
    status: Literal["success", "failed"],
    error_message: str | None = None,
) -> None:

    with engine.begin() as connection:
        connection.execute(
            text("""
                UPDATE metadata.pipeline_runs
                SET
                    status = :status,
                    finished_at = NOW(),
                    error_message = :error_message
                WHERE run_id = :run_id
            """),
            {
                "run_id": run_id,
                "status": status,
                "error_message": error_message,
            },
        )
