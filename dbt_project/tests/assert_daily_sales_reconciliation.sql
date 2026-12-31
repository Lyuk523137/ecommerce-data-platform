with fact_totals as (

    select
        count(*) as total_orders,
        coalesce(sum(order_total_usd), 0) as gross_order_value_usd

    from {{ ref('fct_orders') }}

),

mart_totals as (

    select
        coalesce(sum(total_orders), 0) as total_orders,
        coalesce(sum(gross_order_value_usd), 0) as gross_order_value_usd,
        coalesce(sum(collected_payment_usd), 0) as collected_payment_usd

    from {{ ref('mart_daily_sales') }}

),

payment_totals as (

    select
        coalesce(sum(successful_amount_usd), 0) as collected_payment_usd

    from {{ ref('fct_payments') }}

)

select
    f.total_orders as fact_total_orders,
    m.total_orders as mart_total_orders,
    f.gross_order_value_usd as fact_gross_order_value_usd,
    m.gross_order_value_usd as mart_gross_order_value_usd,
    p.collected_payment_usd as fact_collected_payment_usd,
    m.collected_payment_usd as mart_collected_payment_usd

from fact_totals f
cross join mart_totals m
cross join payment_totals p

where f.total_orders <> m.total_orders
    or f.gross_order_value_usd <> m.gross_order_value_usd
    or p.collected_payment_usd <> m.collected_payment_usd
