with daily_orders as (

    select
        order_date,
        count(*) as total_orders,

        count(*) filter (
            where is_paid
        ) as paid_orders,

        count(*) filter (
            where order_status = 'cancelled'
        ) as cancelled_orders,

        count(distinct customer_id) as unique_customers,

        coalesce(
            sum(total_quantity) filter (where is_paid),
            0
        ) as units_sold,

        sum(order_total_cents) as gross_order_value_cents,

        coalesce(
            sum(order_total_cents) filter (where is_paid),
            0
        ) as paid_order_value_cents

    from {{ ref('fct_orders') }}
    group by order_date

),

daily_payments as (

    select
        payment_date,
        sum(successful_amount_cents) as collected_payment_cents

    from {{ ref('fct_payments') }}
    group by payment_date

)

select
    d.date_day as sales_date,
    d.year,
    d.month,
    d.day_name,
    d.is_weekend,

    coalesce(o.total_orders, 0) as total_orders,
    coalesce(o.paid_orders, 0) as paid_orders,
    coalesce(o.cancelled_orders, 0) as cancelled_orders,
    coalesce(o.unique_customers, 0) as unique_customers,
    coalesce(o.units_sold, 0) as units_sold,

    coalesce(o.gross_order_value_cents, 0) / 100.0
        as gross_order_value_usd,

    coalesce(o.paid_order_value_cents, 0) / 100.0
        as paid_order_value_usd,

    coalesce(p.collected_payment_cents, 0) / 100.0
        as collected_payment_usd,

    coalesce(
        round(
            o.paid_order_value_cents / 100.0
            / nullif(o.paid_orders, 0),
            2
        ),
        0
    ) as average_paid_order_value_usd,

    coalesce(
        round(
            o.paid_orders * 100.0
            / nullif(o.total_orders, 0),
            2
        ),
        0
    ) as payment_success_rate_pct

from {{ ref('dim_date') }} d

left join daily_orders o
    on d.date_day = o.order_date

left join daily_payments p
    on d.date_day = p.payment_date
