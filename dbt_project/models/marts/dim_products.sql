select
    product_id,
    product_name,
    category,
    price_cents,
    price_usd,
    created_at,
    updated_at

from {{ ref('stg_products') }}
