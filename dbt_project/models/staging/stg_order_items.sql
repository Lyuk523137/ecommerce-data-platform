select
    order_item_id,
    order_id,
    product_id,
    quantity,
    unit_price_cents,
    unit_price_cents / 100.0 as unit_price_usd,
    quantity * unit_price_cents as line_total_cents,
    quantity * unit_price_cents / 100.0 as line_total_usd,
    created_at,
    updated_at,
    ingested_at

from {{ source('ecommerce_raw', 'order_items') }}
