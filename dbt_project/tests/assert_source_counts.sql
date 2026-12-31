{% set models = [
    ('customers', 'dim_customers'),
    ('products', 'dim_products'),
    ('orders', 'fct_orders'),
    ('order_items', 'fct_order_items'),
    ('payments', 'fct_payments')
] %}

{% for source_name, model_name in models %}

select
    '{{ source_name }}' as entity,
    source_counts.record_count as source_count,
    model_counts.record_count as model_count

from (
    select count(*) as record_count
    from {{ source('ecommerce_raw', source_name) }}
) source_counts

cross join (
    select count(*) as record_count
    from {{ ref(model_name) }}
) model_counts

where source_counts.record_count <> model_counts.record_count
    or source_counts.record_count = 0

{% if not loop.last %}
union all
{% endif %}

{% endfor %}
