from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import httpx
import structlog
from sqlalchemy.engine import Engine

from ecommerce_data_platform.ingestion.entities import EntityConfig
from ecommerce_data_platform.ingestion.extractor import iter_pages
from ecommerce_data_platform.ingestion.loader import RawLoader
from ecommerce_data_platform.ingestion.metadata import (
    finish_run,
    get_watermark,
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
    checkpoint_source: str | None = None,
) -> PipelineResult:

    if checkpoint_source is not None and updated_before is None:
        raise ValueError("A checkpoint requires an extraction cutoff.")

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

        checkpoint = None

        if (
            checkpoint_source is not None
            and updated_before is not None
            and result.rejected == 0
        ):
            checkpoint = (
                checkpoint_source,
                updated_before,
            )

        elif checkpoint_source is not None and result.rejected:
            log.warning(
                "watermark_not_advanced",
                reason="rejected_records",
                rejected=result.rejected,
            )

        finish_run(
            engine,
            run_id,
            status="success",
            checkpoint=checkpoint,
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


def ingest_incremental(
    client: httpx.Client,
    engine: Engine,
    loader: RawLoader,
    entity: EntityConfig,
    *,
    page_size: int = 100,
    lookback: timedelta = timedelta(minutes=5),
    full: bool = False,
    cutoff: datetime | None = None,
    pipeline_name: str = "ecommerce_ingestion",
    checkpoint_source: str | None = None,
) -> PipelineResult:

    if lookback < timedelta(0):
        raise ValueError("Lookback cannot be negative.")

    source_name = checkpoint_source or f"ecommerce_api.{entity.name}"

    previous_watermark = get_watermark(
        engine,
        source_name,
    )

    updated_before = cutoff if cutoff is not None else datetime.now(UTC)

    if updated_before.utcoffset() is None:
        raise ValueError("Extraction cutoff must be timezone-aware.")

    updated_before = updated_before.astimezone(UTC)

    if previous_watermark is not None and updated_before <= previous_watermark:
        raise ValueError("Extraction cutoff must be newer than the watermark.")

    updated_since = None

    if previous_watermark is not None and not full:
        updated_since = previous_watermark - lookback

    logger.info(
        "extraction_window",
        entity=entity.name,
        mode=("full" if updated_since is None else "incremental"),
        previous_watermark=previous_watermark,
        updated_since=updated_since,
        updated_before=updated_before,
        lookback_seconds=lookback.total_seconds(),
    )

    return ingest_entity(
        client,
        engine,
        loader,
        entity,
        page_size=page_size,
        updated_since=updated_since,
        updated_before=updated_before,
        pipeline_name=pipeline_name,
        checkpoint_source=source_name,
    )
