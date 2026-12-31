with orders as (

    select * from {{ ref('stg_orders') }}

),

items as (

    select
        order_id,
        count(*) as line_item_count,
        sum(quantity) as total_quantity,
        sum(line_total_cents) as calculated_total_cents
    from {{ ref('stg_order_items') }}
    group by order_id

),

payments as (

    select
        order_id,
        count(*) as payment_count,
        count(*) filter (
            where payment_status = 'succeeded'
        ) as successful_payment_count,

        coalesce(
            sum(amount_cents) filter (
                where payment_status = 'succeeded'
            ),
            0
        ) as paid_amount_cents

    from {{ ref('stg_payments') }}
    group by order_id

)

select
    o.*,
    coalesce(i.line_item_count, 0) as line_item_count,
    coalesce(i.total_quantity, 0) as total_quantity,
    coalesce(i.calculated_total_cents, 0) as calculated_total_cents,
    coalesce(p.payment_count, 0) as payment_count,
    coalesce(p.successful_payment_count, 0) as successful_payment_count,
    coalesce(p.paid_amount_cents, 0) as paid_amount_cents,
    coalesce(p.paid_amount_cents, 0) / 100.0 as paid_amount_usd,
    coalesce(p.successful_payment_count, 0) > 0 as is_paid

from orders o

left join items i
    on o.order_id = i.order_id

left join payments p
    on o.order_id = p.order_id
