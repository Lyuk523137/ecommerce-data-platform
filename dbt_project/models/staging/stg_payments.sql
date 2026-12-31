select
    payment_id,
    order_id,
    lower(trim(payment_method)) as payment_method,
    lower(trim(status)) as payment_status,
    amount_cents,
    amount_cents / 100.0 as amount_usd,
    (created_at at time zone 'UTC')::date as payment_date,
    created_at,
    updated_at,
    ingested_at

from {{ source('ecommerce_raw', 'payments') }}
