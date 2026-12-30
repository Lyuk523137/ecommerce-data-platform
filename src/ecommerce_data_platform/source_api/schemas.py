from datetime import UTC, datetime

from pydantic import BaseModel, field_validator


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


class SourceRecord(BaseModel):
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def normalize_timestamp(
        cls,
        value: datetime,
    ) -> datetime:
        return as_utc(value)


class CustomerRead(SourceRecord):
    customer_id: int
    name: str
    email: str
    country: str


class ProductRead(SourceRecord):
    product_id: int
    name: str
    category: str
    price_cents: int


class OrderRead(SourceRecord):
    order_id: int
    customer_id: int
    status: str
    total_cents: int


class OrderItemRead(SourceRecord):
    order_item_id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price_cents: int


class PaymentRead(SourceRecord):
    payment_id: int
    order_id: int
    amount_cents: int
    payment_method: str
    status: str


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None = None
