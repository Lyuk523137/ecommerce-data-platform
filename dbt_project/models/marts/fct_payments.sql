select
    p.payment_id,
    p.order_id,
    o.customer_id,
    p.payment_date,
    p.payment_method,
    p.payment_status,
    p.amount_cents,
    p.amount_usd,

    case
        when p.payment_status = 'succeeded'
            then p.amount_cents
        else 0
    end as successful_amount_cents,

    case
        when p.payment_status = 'succeeded'
            then p.amount_usd
        else 0
    end as successful_amount_usd,

    p.created_at,
    p.updated_at,
    p.ingested_at

from {{ ref('stg_payments') }} p

left join {{ ref('fct_orders') }} o
    on p.order_id = o.order_id
