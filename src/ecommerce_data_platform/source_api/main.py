from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from sqlalchemy import Table, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from ecommerce_data_platform.source_api.database import (
    DEFAULT_DATABASE_PATH,
    create_source_engine,
)
from ecommerce_data_platform.source_api.models import (
    Base,
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
)
from ecommerce_data_platform.source_api.pagination import (
    PageQuery,
)
from ecommerce_data_platform.source_api.repository import (
    fetch_page,
)
from ecommerce_data_platform.source_api.schemas import (
    CustomerRead,
    OrderItemRead,
    OrderRead,
    Page,
    PaymentRead,
    ProductRead,
)


def get_source_engine(request: Request) -> Engine:
    return request.app.state.engine


EngineDependency = Annotated[
    Engine,
    Depends(get_source_engine),
]

PageParams = Annotated[
    PageQuery,
    Query(),
]


def read_page(
    engine: Engine,
    table: Table,
    id_column: str,
    params: PageQuery,
) -> dict[str, Any]:

    try:
        return fetch_page(
            engine,
            table,
            id_column,
            params,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error


def create_app(
    database_path: Path = DEFAULT_DATABASE_PATH,
) -> FastAPI:

    @asynccontextmanager
    async def lifespan(
        app: FastAPI,
    ) -> AsyncIterator[None]:

        if not database_path.is_file():
            raise RuntimeError(
                "Source database does not exist. Run the seed script first."
            )

        engine = create_source_engine(database_path)

        try:
            expected_tables = set(Base.metadata.tables)

            actual_tables = set(inspect(engine).get_table_names())

            missing_tables = expected_tables - actual_tables

            if missing_tables:
                raise RuntimeError(f"Missing source tables: {missing_tables}")

            app.state.engine = engine

            yield

        finally:
            engine.dispose()

    app = FastAPI(
        title="E-commerce Source API",
        description=(
            "Simulated e-commerce operational source system "
            "for an end-to-end Data Engineering platform."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    @app.get("/health", tags=["System"])
    def health(
        engine: EngineDependency,
    ) -> dict[str, str]:

        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

        except SQLAlchemyError as error:
            raise HTTPException(
                status_code=503,
                detail="Source database is unavailable.",
            ) from error

        return {
            "status": "healthy",
            "database": "connected",
        }

    @app.get(
        "/api/v1/customers",
        response_model=Page[CustomerRead],
        tags=["Customers"],
    )
    def list_customers(
        params: PageParams,
        engine: EngineDependency,
    ) -> dict[str, Any]:

        return read_page(
            engine,
            Customer.__table__,
            "customer_id",
            params,
        )

    @app.get(
        "/api/v1/products",
        response_model=Page[ProductRead],
        tags=["Products"],
    )
    def list_products(
        params: PageParams,
        engine: EngineDependency,
    ) -> dict[str, Any]:

        return read_page(
            engine,
            Product.__table__,
            "product_id",
            params,
        )

    @app.get(
        "/api/v1/orders",
        response_model=Page[OrderRead],
        tags=["Orders"],
    )
    def list_orders(
        params: PageParams,
        engine: EngineDependency,
    ) -> dict[str, Any]:

        return read_page(
            engine,
            Order.__table__,
            "order_id",
            params,
        )

    @app.get(
        "/api/v1/order-items",
        response_model=Page[OrderItemRead],
        tags=["Order Items"],
    )
    def list_order_items(
        params: PageParams,
        engine: EngineDependency,
    ) -> dict[str, Any]:

        return read_page(
            engine,
            OrderItem.__table__,
            "order_item_id",
            params,
        )

    @app.get(
        "/api/v1/payments",
        response_model=Page[PaymentRead],
        tags=["Payments"],
    )
    def list_payments(
        params: PageParams,
        engine: EngineDependency,
    ) -> dict[str, Any]:

        return read_page(
            engine,
            Payment.__table__,
            "payment_id",
            params,
        )

    return app


app = create_app()
