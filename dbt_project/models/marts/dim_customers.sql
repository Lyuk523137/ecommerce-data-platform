select
    c.customer_id,
    c.customer_name,
    c.email,
    c.country_code,

    coalesce(m.total_orders, 0) as total_orders,
    coalesce(m.paid_orders, 0) as paid_orders,
    coalesce(m.cancelled_orders, 0) as cancelled_orders,
    coalesce(m.lifetime_paid_cents, 0) as lifetime_paid_cents,
    coalesce(m.lifetime_paid_usd, 0) as lifetime_paid_usd,

    m.first_order_date,
    m.last_order_date,

    c.created_at,
    c.updated_at

from {{ ref('stg_customers') }} c

left join {{ ref('int_customer_metrics') }} m
    on c.customer_id = m.customer_id
