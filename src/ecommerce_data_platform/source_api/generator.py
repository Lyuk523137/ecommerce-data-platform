import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from faker import Faker
from sqlalchemy import func, insert, select
from sqlalchemy.engine import Engine

from ecommerce_data_platform.source_api.models import (
    Base,
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
)


@dataclass(frozen=True)
class SeedConfig:
    customers: int = 100
    products: int = 50
    orders: int = 1000
    seed: int = 42
    batch_size: int = 1000


CATEGORIES = [
    "Electronics",
    "Clothing",
    "Home & Garden",
    "Sports",
    "Books",
    "Beauty",
    "Toys",
]


COUNTRIES = [
    "US",
    "GB",
    "DE",
    "AT",
    "CZ",
    "SK",
    "PL",
    "FR",
    "NL",
    "UA",
]


PAYMENT_METHODS = [
    "credit_card",
    "debit_card",
    "paypal",
    "bank_transfer",
]


def seed_database(
    engine: Engine,
    config: SeedConfig,
    *,
    reset: bool = False,
) -> dict[str, int]:

    if (
        min(
            config.customers,
            config.products,
            config.orders,
            config.batch_size,
        )
        <= 0
    ):
        raise ValueError("Record counts and batch size must be positive.")

    rng = random.Random(config.seed)

    fake = Faker("en_US")
    fake.seed_instance(config.seed)

    start_date = datetime(2025, 1, 1)
    catalog_date = start_date - timedelta(days=365)

    Base.metadata.create_all(engine)

    customers = []
    products = []

    for customer_id in range(1, config.customers + 1):
        customers.append(
            {
                "customer_id": customer_id,
                "name": fake.name(),
                "email": f"customer{customer_id}@example.com",
                "country": rng.choice(COUNTRIES),
                "created_at": catalog_date,
                "updated_at": catalog_date,
            }
        )

    product_prices = {}

    for product_id in range(1, config.products + 1):
        category = rng.choice(CATEGORIES)
        price_cents = rng.randint(499, 150_000)

        product_prices[product_id] = price_cents

        products.append(
            {
                "product_id": product_id,
                "name": f"{fake.word().title()} {category} {product_id}",
                "category": category,
                "price_cents": price_cents,
                "created_at": catalog_date,
                "updated_at": catalog_date,
            }
        )

    item_id = 0

    order_batch: list[dict[str, Any]] = []
    item_batch: list[dict[str, Any]] = []
    payment_batch: list[dict[str, Any]] = []

    with engine.begin() as connection:
        tables = Base.metadata.sorted_tables

        if reset:
            for table in reversed(tables):
                connection.execute(table.delete())

        elif any(
            connection.scalar(select(func.count()).select_from(table))
            for table in tables
        ):
            raise ValueError(
                "Source database already contains data. Use --reset to regenerate it."
            )

        connection.execute(
            insert(Customer.__table__),
            customers,
        )

        connection.execute(
            insert(Product.__table__),
            products,
        )

        for order_id in range(1, config.orders + 1):
            created_at = start_date + timedelta(
                seconds=rng.randint(0, 365 * 86400 - 1),
            )

            customer_id = rng.randint(
                1,
                config.customers,
            )

            status = rng.choices(
                population=[
                    "delivered",
                    "shipped",
                    "paid",
                    "pending",
                    "cancelled",
                ],
                weights=[55, 20, 15, 5, 5],
                k=1,
            )[0]

            number_of_items = rng.randint(1, 5)
            total_cents = 0

            for _ in range(number_of_items):
                item_id += 1

                product_id = rng.randint(
                    1,
                    config.products,
                )

                quantity = rng.randint(1, 3)
                unit_price = product_prices[product_id]

                total_cents += quantity * unit_price

                item_batch.append(
                    {
                        "order_item_id": item_id,
                        "order_id": order_id,
                        "product_id": product_id,
                        "quantity": quantity,
                        "unit_price_cents": unit_price,
                        "created_at": created_at,
                        "updated_at": created_at,
                    }
                )

            order_batch.append(
                {
                    "order_id": order_id,
                    "customer_id": customer_id,
                    "status": status,
                    "total_cents": total_cents,
                    "created_at": created_at,
                    "updated_at": created_at,
                }
            )

            if status == "pending":
                payment_status = "pending"
            elif status == "cancelled":
                payment_status = "failed"
            else:
                payment_status = "succeeded"

            payment_batch.append(
                {
                    "payment_id": order_id,
                    "order_id": order_id,
                    "amount_cents": total_cents,
                    "payment_method": rng.choice(PAYMENT_METHODS),
                    "status": payment_status,
                    "created_at": created_at,
                    "updated_at": created_at,
                }
            )

            if len(order_batch) >= config.batch_size or order_id == config.orders:
                connection.execute(
                    insert(Order.__table__),
                    order_batch,
                )

                connection.execute(
                    insert(OrderItem.__table__),
                    item_batch,
                )

                connection.execute(
                    insert(Payment.__table__),
                    payment_batch,
                )

                order_batch.clear()
                item_batch.clear()
                payment_batch.clear()

    return {
        "customers": config.customers,
        "products": config.products,
        "orders": config.orders,
        "order_items": item_id,
        "payments": config.orders,
    }
