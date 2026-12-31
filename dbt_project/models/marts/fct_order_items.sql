select
    i.order_item_id,
    i.order_id,
    i.product_id,
    o.customer_id,
    o.order_date,
    o.order_status,
    o.is_paid,
    i.quantity,
    i.unit_price_cents,
    i.unit_price_usd,
    i.line_total_cents,
    i.line_total_usd,
    i.created_at,
    i.updated_at,
    i.ingested_at

from {{ ref('stg_order_items') }} i

left join {{ ref('fct_orders') }} o
    on i.order_id = o.order_id
