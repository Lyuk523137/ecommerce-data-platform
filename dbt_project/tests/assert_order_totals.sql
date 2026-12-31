select
    order_id,
    order_total_cents,
    calculated_total_cents,
    line_item_count

from {{ ref('fct_orders') }}

where order_total_cents <> calculated_total_cents
    or line_item_count = 0
