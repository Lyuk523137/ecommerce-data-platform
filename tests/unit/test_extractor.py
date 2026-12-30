import httpx
import pytest
from tenacity import wait_none

from ecommerce_data_platform.ingestion import extractor
from ecommerce_data_platform.ingestion.entities import CUSTOMERS
from ecommerce_data_platform.ingestion.extractor import (
    ExtractionError,
    iter_pages,
)


def test_pagination() -> None:

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:

        requests.append(request)

        cursor = request.url.params.get("cursor")

        if cursor is None:
            return httpx.Response(
                200,
                json={
                    "items": [
                        {"customer_id": 1},
                        {"customer_id": 2},
                    ],
                    "next_cursor": "page-2",
                },
            )

        assert cursor == "page-2"

        return httpx.Response(
            200,
            json={
                "items": [
                    {"customer_id": 3},
                ],
                "next_cursor": None,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://test",
    ) as client:
        pages = list(
            iter_pages(
                client,
                CUSTOMERS,
                page_size=2,
            )
        )

    assert pages == [
        [
            {"customer_id": 1},
            {"customer_id": 2},
        ],
        [
            {"customer_id": 3},
        ],
    ]

    assert len(requests) == 2


def test_retry_on_temporary_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:

    monkeypatch.setattr(
        extractor,
        "_get_response",
        extractor._get_response.retry_with(wait=wait_none()),
    )

    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:

        nonlocal attempts

        attempts += 1

        if attempts < 3:
            return httpx.Response(503)

        return httpx.Response(
            200,
            json={
                "items": [
                    {"customer_id": 1},
                ],
                "next_cursor": None,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://test",
    ) as client:
        pages = list(iter_pages(client, CUSTOMERS))

    assert attempts == 3
    assert pages == [[{"customer_id": 1}]]


def test_no_retry_on_permanent_failure() -> None:

    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:

        nonlocal attempts

        attempts += 1

        return httpx.Response(404)

    with (
        httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://test",
        ) as client,
        pytest.raises(httpx.HTTPStatusError),
    ):
        list(iter_pages(client, CUSTOMERS))

    assert attempts == 1


def test_repeated_cursor_detection() -> None:

    def handler(request: httpx.Request) -> httpx.Response:

        return httpx.Response(
            200,
            json={
                "items": [
                    {"customer_id": 1},
                ],
                "next_cursor": "same-cursor",
            },
        )

    with (
        httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://test",
        ) as client,
        pytest.raises(
            ExtractionError,
            match="Repeated pagination cursor",
        ),
    ):
        list(iter_pages(client, CUSTOMERS))


def test_invalid_response_structure() -> None:

    def handler(request: httpx.Request) -> httpx.Response:

        return httpx.Response(
            200,
            json={
                "unexpected_field": [],
            },
        )

    with (
        httpx.Client(
            transport=httpx.MockTransport(handler),
            base_url="http://test",
        ) as client,
        pytest.raises(
            ExtractionError,
            match="Invalid API response",
        ),
    ):
        list(iter_pages(client, CUSTOMERS))


def test_empty_response() -> None:

    def handler(request: httpx.Request) -> httpx.Response:

        return httpx.Response(
            200,
            json={
                "items": [],
                "next_cursor": None,
            },
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="http://test",
    ) as client:
        pages = list(iter_pages(client, CUSTOMERS))

    assert pages == []
