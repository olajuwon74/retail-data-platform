
{{ config(materialized='table') }}

SELECT
    MD5('product-' || p.product_id::TEXT) AS product_key,
    p.product_id,
    p.sku,
    p.product_name,
    p.category_id,
    c.category_name,
    p.unit_price,
    p.cost_price,
    p.is_active
FROM {{ ref('stg_products') }} p
LEFT JOIN {{ ref('stg_categories') }} c
    ON p.category_id = c.category_id
