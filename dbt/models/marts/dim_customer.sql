
{{ config(materialized='table') }}

SELECT
    MD5('customer-' || customer_id::TEXT) AS customer_key,
    customer_id,
    first_name,
    last_name,
    email,
    phone,
    signup_date,
    is_active
FROM {{ ref('stg_customers') }}
