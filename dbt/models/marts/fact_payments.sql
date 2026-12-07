
{{
    config(materialized='table')
}}

SELECT
    p.payment_id,
    p.order_id,

    dc.customer_key,

    created_date.date_key AS payment_created_date_key,
    paid_date.date_key AS paid_date_key,

    p.payment_method,
    p.payment_status,
    p.amount,
    p.transaction_ref,

    p.created_at,
    p.paid_at

FROM {{ ref('stg_payments') }} p

INNER JOIN {{ ref('stg_orders') }} o
    ON p.order_id = o.order_id

INNER JOIN {{ ref('dim_customer') }} dc
    ON o.customer_id = dc.customer_id

INNER JOIN {{ ref('dim_date') }} created_date
    ON p.created_at::DATE = created_date.full_date

LEFT JOIN {{ ref('dim_date') }} paid_date
    ON p.paid_at::DATE = paid_date.full_date
