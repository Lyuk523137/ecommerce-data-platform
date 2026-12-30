import base64
from datetime import datetime

from pydantic import (
    AwareDatetime,
    BaseModel,
    Field,
)

from ecommerce_data_platform.source_api.schemas import (
    as_utc,
)


class PageQuery(BaseModel):
    limit: int = Field(
        default=100,
        ge=1,
        le=500,
    )

    cursor: str | None = Field(
        default=None,
        max_length=2048,
    )

    updated_since: AwareDatetime | None = None
    updated_before: AwareDatetime | None = None


class Cursor(BaseModel):
    resource: str

    updated_at: AwareDatetime

    record_id: int = Field(gt=0)

    updated_since: AwareDatetime | None = None
    updated_before: AwareDatetime | None = None


def encode_cursor(cursor: Cursor) -> str:
    payload = cursor.model_dump_json()

    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")


def decode_cursor(token: str) -> Cursor:
    try:
        payload = base64.b64decode(
            token,
            altchars=b"-_",
            validate=True,
        )

        return Cursor.model_validate_json(payload)

    except ValueError as error:
        raise ValueError("Invalid pagination cursor.") from error


def to_sqlite_timestamp(value: datetime) -> datetime:
    return as_utc(value).replace(tzinfo=None)
