from dataclasses import dataclass


@dataclass(frozen=True)
class EntityConfig:
    name: str
    endpoint: str
    table_name: str
    primary_key: str
    columns: tuple[str, ...]


COMMON_COLUMNS = (
    "created_at",
    "updated_at",
)


CUSTOMERS = EntityConfig(
    name="customers",
    endpoint="/api/v1/customers",
    table_name="customers",
    primary_key="customer_id",
    columns=(
        "customer_id",
        "name",
        "email",
        "country",
        *COMMON_COLUMNS,
    ),
)


PRODUCTS = EntityConfig(
    name="products",
    endpoint="/api/v1/products",
    table_name="products",
    primary_key="product_id",
    columns=(
        "product_id",
        "name",
        "category",
        "price_cents",
        *COMMON_COLUMNS,
    ),
)


ORDERS = EntityConfig(
    name="orders",
    endpoint="/api/v1/orders",
    table_name="orders",
    primary_key="order_id",
    columns=(
        "order_id",
        "customer_id",
        "status",
        "total_cents",
        *COMMON_COLUMNS,
    ),
)


ORDER_ITEMS = EntityConfig(
    name="order_items",
    endpoint="/api/v1/order-items",
    table_name="order_items",
    primary_key="order_item_id",
    columns=(
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_price_cents",
        *COMMON_COLUMNS,
    ),
)


PAYMENTS = EntityConfig(
    name="payments",
    endpoint="/api/v1/payments",
    table_name="payments",
    primary_key="payment_id",
    columns=(
        "payment_id",
        "order_id",
        "amount_cents",
        "payment_method",
        "status",
        *COMMON_COLUMNS,
    ),
)


ENTITIES: dict[str, EntityConfig] = {
    entity.name: entity
    for entity in (
        CUSTOMERS,
        PRODUCTS,
        ORDERS,
        ORDER_ITEMS,
        PAYMENTS,
    )
}
