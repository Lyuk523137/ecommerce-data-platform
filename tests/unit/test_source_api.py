from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ecommerce_data_platform.source_api.database import (
    create_source_engine,
)
from ecommerce_data_platform.source_api.generator import (
    SeedConfig,
    seed_database,
)
from ecommerce_data_platform.source_api.main import (
    create_app,
)


@pytest.fixture
def client(
    tmp_path: Path,
) -> Iterator[TestClient]:

    database_path = tmp_path / "test_api.db"

    engine = create_source_engine(database_path)

    try:
        seed_database(
            engine,
            SeedConfig(
                customers=10,
                products=5,
                orders=20,
            ),
        )

    finally:
        engine.dispose()

    app = create_app(database_path)

    with TestClient(app) as test_client:
        yield test_client


def test_health(client: TestClient) -> None:

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "database": "connected",
    }


@pytest.mark.parametrize(
    "endpoint,id_column",
    [
        ("customers", "customer_id"),
        ("products", "product_id"),
        ("orders", "order_id"),
        ("order-items", "order_item_id"),
        ("payments", "payment_id"),
    ],
)
def test_source_endpoints(
    client: TestClient,
    endpoint: str,
    id_column: str,
) -> None:

    response = client.get(
        f"/api/v1/{endpoint}",
        params={"limit": 2},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["items"]) == 2

    assert data["next_cursor"] is not None

    for item in data["items"]:
        assert id_column in item
        assert "created_at" in item
        assert "updated_at" in item


def test_cursor_pagination(
    client: TestClient,
) -> None:

    customer_ids = []
    cursor = None

    for _ in range(4):
        params = {"limit": 3}

        if cursor is not None:
            params["cursor"] = cursor

        response = client.get(
            "/api/v1/customers",
            params=params,
        )

        assert response.status_code == 200

        data = response.json()

        customer_ids.extend(item["customer_id"] for item in data["items"])

        cursor = data["next_cursor"]

    assert customer_ids == list(range(1, 11))

    assert cursor is None


def test_timestamp_filter(
    client: TestClient,
) -> None:

    start = "2025-01-01T00:00:00Z"
    end = "2025-07-01T00:00:00Z"

    response = client.get(
        "/api/v1/orders",
        params={
            "updated_since": start,
            "updated_before": end,
        },
    )

    assert response.status_code == 200

    filtered_items = response.json()["items"]

    all_response = client.get(
        "/api/v1/orders",
        params={"limit": 500},
    )

    assert all_response.status_code == 200

    all_items = all_response.json()["items"]

    expected = [
        item
        for item in all_items
        if (
            datetime.fromisoformat(start)
            <= datetime.fromisoformat(item["updated_at"])
            < datetime.fromisoformat(end)
        )
    ]

    assert filtered_items == expected


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 501},
        {"cursor": "invalid-cursor"},
        {"updated_since": "2025-01-01T00:00:00"},
        {
            "updated_since": "2025-07-01T00:00:00Z",
            "updated_before": "2025-01-01T00:00:00Z",
        },
    ],
)
def test_invalid_query_parameters(
    client: TestClient,
    params: dict,
) -> None:

    response = client.get(
        "/api/v1/orders",
        params=params,
    )

    assert response.status_code == 422


def test_cursor_resource_mismatch(
    client: TestClient,
) -> None:

    first_response = client.get(
        "/api/v1/customers",
        params={"limit": 2},
    )

    assert first_response.status_code == 200

    cursor = first_response.json()["next_cursor"]

    response = client.get(
        "/api/v1/orders",
        params={"cursor": cursor},
    )

    assert response.status_code == 422
