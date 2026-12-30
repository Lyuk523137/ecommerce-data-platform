from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

import httpx
import structlog
from sqlalchemy.engine import Engine

from ecommerce_data_platform.ingestion.entities import EntityConfig
from ecommerce_data_platform.ingestion.extractor import iter_pages
from ecommerce_data_platform.ingestion.loader import RawLoader
from ecommerce_data_platform.ingestion.metadata import (
    finish_run,
    save_rejected_records,
    start_run,
    update_run_counts,
)
from ecommerce_data_platform.ingestion.validator import validate_page

logger = structlog.get_logger(__name__)


@dataclass
class PipelineResult:
    run_id: UUID
    entity: str
    extracted: int = 0
    loaded: int = 0
    skipped: int = 0
    rejected: int = 0


def ingest_entity(
    client: httpx.Client,
    engine: Engine,
    loader: RawLoader,
    entity: EntityConfig,
    *,
    page_size: int = 100,
    updated_since: datetime | None = None,
    updated_before: datetime | None = None,
    pipeline_name: str = "ecommerce_ingestion",
) -> PipelineResult:

    run_id = start_run(
        engine,
        entity,
        pipeline_name,
    )

    result = PipelineResult(
        run_id=run_id,
        entity=entity.name,
    )

    log = logger.bind(
        run_id=str(run_id),
        entity=entity.name,
    )

    log.info("pipeline_started")

    try:
        for page in iter_pages(
            client,
            entity,
            page_size=page_size,
            updated_since=updated_since,
            updated_before=updated_before,
        ):
            validation = validate_page(
                entity,
                page,
            )

            rejected_count = len(validation.rejected_records)

            with engine.begin() as connection:
                load_result = loader.load_page(
                    connection,
                    entity,
                    validation.valid_records,
                )

                save_rejected_records(
                    connection,
                    run_id,
                    entity,
                    validation.rejected_records,
                )

                update_run_counts(
                    connection,
                    run_id,
                    extracted=len(page),
                    loaded=load_result.records_loaded,
                    rejected=rejected_count,
                )

            result.extracted += len(page)
            result.loaded += load_result.records_loaded
            result.skipped += load_result.records_skipped
            result.rejected += rejected_count

        finish_run(
            engine,
            run_id,
            status="success",
        )

    except Exception as error:
        error_message = (
            f"{type(error).__name__}: ingestion failed. See pipeline logs for details."
        )

        try:
            finish_run(
                engine,
                run_id,
                status="failed",
                error_message=error_message,
            )

        except Exception:  # noqa: BLE001
            # Never mask the original pipeline error with a bookkeeping failure.
            log.error("failed_to_update_run_status")

        log.error(
            "pipeline_failed",
            error_type=type(error).__name__,
        )

        raise

    log.info(
        "pipeline_completed",
        extracted=result.extracted,
        loaded=result.loaded,
        skipped=result.skipped,
        rejected=result.rejected,
    )

    return result
