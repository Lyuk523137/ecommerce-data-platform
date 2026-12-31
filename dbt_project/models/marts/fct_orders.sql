select
    order_id,
    customer_id,
    order_date,
    order_status,
    order_total_cents,
    order_total_usd,
    calculated_total_cents,
    line_item_count,
    total_quantity,
    payment_count,
    successful_payment_count,
    paid_amount_cents,
    paid_amount_usd,
    is_paid,
    created_at,
    updated_at,
    ingested_at

from {{ ref('int_orders_enriched') }}
