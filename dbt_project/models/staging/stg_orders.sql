select
    order_id,
    customer_id,
    lower(trim(status)) as order_status,
    total_cents as order_total_cents,
    total_cents / 100.0 as order_total_usd,
    (created_at at time zone 'UTC')::date as order_date,
    created_at,
    updated_at,
    ingested_at

from {{ source('ecommerce_raw', 'orders') }}
