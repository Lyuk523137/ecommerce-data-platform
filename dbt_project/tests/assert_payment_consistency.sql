with payments as (

    select
        order_id,
        count(*) as payment_count,
        sum(amount_cents) as payment_amount_cents

    from {{ ref('fct_payments') }}
    group by order_id

)

select
    o.order_id,
    o.order_total_cents,
    p.payment_count,
    p.payment_amount_cents

from {{ ref('fct_orders') }} o

left join payments p
    on o.order_id = p.order_id

where coalesce(p.payment_count, 0) <> 1
    or p.payment_amount_cents
        is distinct from o.order_total_cents
