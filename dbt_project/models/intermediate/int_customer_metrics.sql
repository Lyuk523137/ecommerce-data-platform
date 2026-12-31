select
    customer_id,

    count(*) as total_orders,

    count(*) filter (
        where is_paid
    ) as paid_orders,

    count(*) filter (
        where order_status = 'cancelled'
    ) as cancelled_orders,

    min(order_date) as first_order_date,
    max(order_date) as last_order_date,

    sum(paid_amount_cents) as lifetime_paid_cents,
    sum(paid_amount_cents) / 100.0 as lifetime_paid_usd

from {{ ref('int_orders_enriched') }}

group by customer_id
