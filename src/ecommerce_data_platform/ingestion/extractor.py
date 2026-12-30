from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
import structlog
from pydantic import BaseModel, ConfigDict, Field
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_random_exponential,
)

from ecommerce_data_platform.ingestion.entities import EntityConfig

logger = structlog.get_logger(__name__)


class ExtractionError(RuntimeError):
    """Raised when the source API returns unexpected data."""


class ApiPage(BaseModel):
    model_config = ConfigDict(strict=True)

    items: list[Any]

    next_cursor: str | None = Field(
        min_length=1,
        max_length=2048,
    )


def is_retryable(error: BaseException) -> bool:

    if isinstance(
        error,
        (
            httpx.TimeoutException,
            httpx.NetworkError,
            httpx.RemoteProtocolError,
        ),
    ):
        return True

    if isinstance(error, httpx.HTTPStatusError):
        return error.response.status_code in {
            408,
            429,
            500,
            502,
            503,
            504,
        }

    return False


@retry(
    retry=retry_if_exception(is_retryable),
    stop=stop_after_attempt(4),
    wait=wait_random_exponential(
        multiplier=1,
        max=8,
    ),
    reraise=True,
)
def _get_response(
    client: httpx.Client,
    endpoint: str,
    params: dict[str, str | int],
) -> httpx.Response:

    response = client.get(
        endpoint,
        params=params,
    )

    response.raise_for_status()

    return response


def format_timestamp(value: datetime) -> str:

    if value.utcoffset() is None:
        raise ValueError("Extraction timestamps must be timezone-aware.")

    return value.astimezone(UTC).isoformat()


def iter_pages(
    client: httpx.Client,
    entity: EntityConfig,
    *,
    page_size: int = 100,
    updated_since: datetime | None = None,
    updated_before: datetime | None = None,
) -> Iterator[list[Any]]:

    if not 1 <= page_size <= 500:
        raise ValueError("Page size must be between 1 and 500.")

    params: dict[str, str | int] = {
        "limit": page_size,
    }

    if updated_since is not None:
        params["updated_since"] = format_timestamp(updated_since)

    if updated_before is not None:
        params["updated_before"] = format_timestamp(updated_before)

    if (
        updated_since is not None
        and updated_before is not None
        and updated_since >= updated_before
    ):
        raise ValueError("updated_since must be earlier than updated_before.")

    seen_cursors: set[str] = set()

    page_number = 0
    total_extracted = 0

    logger.info(
        "extraction_started",
        entity=entity.name,
        page_size=page_size,
    )

    while True:
        response = _get_response(
            client,
            entity.endpoint,
            params,
        )

        try:
            page = ApiPage.model_validate(response.json())

        except ValueError as error:
            raise ExtractionError(f"Invalid API response for {entity.name}.") from error

        if len(page.items) > page_size:
            raise ExtractionError("API returned more records than requested.")

        if page.next_cursor is not None:
            if page.next_cursor in seen_cursors:
                raise ExtractionError("Repeated pagination cursor detected.")

            if not page.items:
                raise ExtractionError("Empty page returned with a next cursor.")

            seen_cursors.add(page.next_cursor)

        page_number += 1
        total_extracted += len(page.items)

        logger.info(
            "page_extracted",
            entity=entity.name,
            page_number=page_number,
            records=len(page.items),
            total_extracted=total_extracted,
            has_more=page.next_cursor is not None,
        )

        if page.items:
            yield page.items

        if page.next_cursor is None:
            break

        params["cursor"] = page.next_cursor

    logger.info(
        "extraction_completed",
        entity=entity.name,
        pages=page_number,
        total_extracted=total_extracted,
    )
