select
    product_id,
    trim(name) as product_name,
    trim(category) as category,
    price_cents,
    price_cents / 100.0 as price_usd,
    created_at,
    updated_at,
    ingested_at

from {{ source('ecommerce_raw', 'products') }}
