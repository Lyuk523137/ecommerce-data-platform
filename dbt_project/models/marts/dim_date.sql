with event_dates as (

    select order_date as event_date
    from {{ ref('stg_orders') }}

    union all

    select payment_date as event_date
    from {{ ref('stg_payments') }}

),

bounds as (

    select
        min(event_date) as start_date,
        max(event_date) as end_date
    from event_dates

),

date_spine as (

    select
        day::date as date_day
    from bounds b
    cross join lateral generate_series(
        b.start_date,
        b.end_date,
        interval '1 day'
    ) as day

)

select
    date_day,
    extract(year from date_day)::integer as year,
    extract(quarter from date_day)::integer as quarter,
    extract(month from date_day)::integer as month,
    trim(to_char(date_day, 'Month')) as month_name,
    extract(week from date_day)::integer as iso_week,
    extract(isoyear from date_day)::integer as iso_year,
    extract(day from date_day)::integer as day_of_month,
    extract(isodow from date_day)::integer as day_of_week,
    trim(to_char(date_day, 'Day')) as day_name,
    extract(isodow from date_day) in (6, 7) as is_weekend

from date_spine
