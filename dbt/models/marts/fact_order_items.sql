
{{
    config(
        materialized='incremental',
        unique_key='order_item_id'
    )
}}

WITH order_lines AS (

    SELECT
        oi.order_item_id,
        oi.order_id,
        oi.product_id,
        o.customer_id,
        o.order_date,
        oi.quantity,
        oi.unit_price,
        oi.discount_pct,
        GREATEST(oi.updated_at, o.updated_at) AS source_updated_at

    FROM {{ ref('stg_order_items') }} oi

    INNER JOIN {{ ref('stg_orders') }} o
        ON oi.order_id = o.order_id

    {% if is_incremental() %}

        WHERE GREATEST(oi.updated_at, o.updated_at) >
            (
                SELECT COALESCE(
                    MAX(source_updated_at),
                    '1900-01-01'::TIMESTAMPTZ
                ) - INTERVAL '1 second'
                FROM {{ this }}
            )

    {% endif %}

)

SELECT
    ol.order_item_id,
    ol.order_id,

    dc.customer_key,
    dp.product_key,
    dd.date_key AS order_date_key,

    ol.quantity,
    ol.unit_price,
    ol.discount_pct,

    (
        ol.quantity * ol.unit_price *
        (1 - ol.discount_pct / 100.0)
    )::NUMERIC(14,2) AS line_total,

    ol.source_updated_at

FROM order_lines ol

INNER JOIN {{ ref('dim_customer') }} dc
    ON ol.customer_id = dc.customer_id

INNER JOIN {{ ref('dim_product') }} dp
    ON ol.product_id = dp.product_id

INNER JOIN {{ ref('dim_date') }} dd
    ON ol.order_date::DATE = dd.full_date
