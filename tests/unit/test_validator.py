from datetime import UTC, datetime

import pytest

from ecommerce_data_platform.ingestion.entities import (
    CUSTOMERS,
    ORDER_ITEMS,
    ORDERS,
    PAYMENTS,
    PRODUCTS,
)
from ecommerce_data_platform.ingestion.validator import (
    validate_page,
)


@pytest.fixture
def valid_customer() -> dict:
    return {
        "customer_id": 1,
        "name": "Test Customer",
        "email": "customer1@example.com",
        "country": "AT",
        "created_at": "2025-01-01T10:00:00Z",
        "updated_at": "2025-01-02T10:00:00Z",
    }


def test_valid_customer(valid_customer: dict) -> None:
    result = validate_page(
        CUSTOMERS,
        [valid_customer],
    )

    assert len(result.valid_records) == 1
    assert result.rejected_records == []

    record = result.valid_records[0]

    assert record["customer_id"] == 1
    assert isinstance(record["created_at"], datetime)
    assert record["created_at"].tzinfo == UTC


@pytest.mark.parametrize(
    "field,value",
    [
        ("customer_id", -1),
        ("customer_id", 0),
        ("customer_id", "1"),
        ("customer_id", True),
        ("email", "invalid-email"),
        ("country", "Austria"),
        ("country", "at"),
        ("name", ""),
        ("name", "   "),
        ("created_at", "invalid-date"),
        ("created_at", "2025-01-01T10:00:00"),
        ("updated_at", "2024-01-01T10:00:00Z"),
    ],
)
def test_invalid_customer(
    valid_customer: dict,
    field: str,
    value,
) -> None:
    record = {
        **valid_customer,
        field: value,
    }

    result = validate_page(
        CUSTOMERS,
        [record],
    )

    assert result.valid_records == []
    assert len(result.rejected_records) == 1
    assert result.rejected_records[0].payload == record


def test_mixed_page(valid_customer: dict) -> None:
    invalid_customer = {
        **valid_customer,
        "customer_id": -2,
    }

    result = validate_page(
        CUSTOMERS,
        [valid_customer, invalid_customer],
    )

    assert len(result.valid_records) == 1
    assert len(result.rejected_records) == 1
    assert result.rejected_records[0].source_id == "-2"


def test_missing_required_field(
    valid_customer: dict,
) -> None:
    valid_customer.pop("email")

    result = validate_page(
        CUSTOMERS,
        [valid_customer],
    )

    assert result.valid_records == []
    assert len(result.rejected_records) == 1


def test_unexpected_field(
    valid_customer: dict,
) -> None:
    valid_customer["unexpected_field"] = "value"

    result = validate_page(
        CUSTOMERS,
        [valid_customer],
    )

    assert result.valid_records == []
    assert len(result.rejected_records) == 1


def test_non_object_record() -> None:
    result = validate_page(
        CUSTOMERS,
        ["invalid record"],
    )

    assert result.valid_records == []
    assert len(result.rejected_records) == 1
    assert result.rejected_records[0].source_id is None


def test_empty_page() -> None:
    result = validate_page(CUSTOMERS, [])

    assert result.valid_records == []
    assert result.rejected_records == []


def test_timezone_normalization(
    valid_customer: dict,
) -> None:
    valid_customer["created_at"] = "2025-01-01T12:00:00+02:00"

    result = validate_page(
        CUSTOMERS,
        [valid_customer],
    )

    assert len(result.valid_records) == 1

    assert result.valid_records[0]["created_at"] == datetime(
        2025, 1, 1, 10, 0, tzinfo=UTC
    )


@pytest.mark.parametrize(
    "entity,record",
    [
        (
            PRODUCTS,
            {
                "product_id": 1,
                "name": "Keyboard",
                "category": "Electronics",
                "price_cents": -100,
            },
        ),
        (
            ORDERS,
            {
                "order_id": 1,
                "customer_id": 1,
                "status": "unknown",
                "total_cents": 1000,
            },
        ),
        (
            ORDER_ITEMS,
            {
                "order_item_id": 1,
                "order_id": 1,
                "product_id": 1,
                "quantity": 0,
                "unit_price_cents": 1000,
            },
        ),
        (
            PAYMENTS,
            {
                "payment_id": 1,
                "order_id": 1,
                "amount_cents": 1000,
                "payment_method": "unknown",
                "status": "succeeded",
            },
        ),
    ],
)
def test_invalid_business_records(
    entity,
    record: dict,
) -> None:
    record = {
        **record,
        "created_at": "2025-01-01T10:00:00Z",
        "updated_at": "2025-01-02T10:00:00Z",
    }

    result = validate_page(entity, [record])

    assert result.valid_records == []
    assert len(result.rejected_records) == 1
