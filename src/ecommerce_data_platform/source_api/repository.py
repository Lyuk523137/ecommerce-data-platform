from typing import Any

from sqlalchemy import Table, and_, or_, select
from sqlalchemy.engine import Engine

from ecommerce_data_platform.source_api.pagination import (
    Cursor,
    PageQuery,
    decode_cursor,
    encode_cursor,
    to_sqlite_timestamp,
)
from ecommerce_data_platform.source_api.schemas import (
    as_utc,
)


def fetch_page(
    engine: Engine,
    table: Table,
    id_column: str,
    params: PageQuery,
) -> dict[str, Any]:

    updated_at = table.c.updated_at
    primary_key = table.c[id_column]

    if (
        params.updated_since is not None
        and params.updated_before is not None
        and params.updated_since >= params.updated_before
    ):
        raise ValueError("updated_since must be earlier than updated_before.")

    statement = select(table)

    if params.updated_since is not None:
        statement = statement.where(
            updated_at >= to_sqlite_timestamp(params.updated_since)
        )

    if params.updated_before is not None:
        statement = statement.where(
            updated_at < to_sqlite_timestamp(params.updated_before)
        )

    if params.cursor is not None:
        cursor = decode_cursor(params.cursor)

        if (
            cursor.resource != table.name
            or cursor.updated_since != params.updated_since
            or cursor.updated_before != params.updated_before
        ):
            raise ValueError(
                "Cursor does not match the requested resource or timestamp filters."
            )

        cursor_timestamp = to_sqlite_timestamp(cursor.updated_at)

        statement = statement.where(
            or_(
                updated_at > cursor_timestamp,
                and_(
                    updated_at == cursor_timestamp,
                    primary_key > cursor.record_id,
                ),
            )
        )

    statement = statement.order_by(
        updated_at,
        primary_key,
    ).limit(params.limit + 1)

    with engine.connect() as connection:
        rows = connection.execute(statement).mappings().all()

    has_more = len(rows) > params.limit

    items = [dict(row) for row in rows[: params.limit]]

    next_cursor = None

    if has_more:
        last_item = items[-1]

        next_cursor = encode_cursor(
            Cursor(
                resource=table.name,
                updated_at=as_utc(last_item["updated_at"]),
                record_id=last_item[id_column],
                updated_since=params.updated_since,
                updated_before=params.updated_before,
            )
        )

    return {
        "items": items,
        "next_cursor": next_cursor,
    }
