
{{ config(materialized='table') }}

WITH date_bounds AS (

    SELECT MIN(date_value)::DATE AS min_date,
           MAX(date_value)::DATE AS max_date
    FROM (
        SELECT order_date::DATE AS date_value
        FROM {{ ref('stg_orders') }}

        UNION ALL

        SELECT paid_at::DATE
        FROM {{ ref('stg_payments') }}
        WHERE paid_at IS NOT NULL

        UNION ALL

        SELECT created_at::DATE
        FROM {{ ref('stg_payments') }}

        UNION ALL

        SELECT signup_date
        FROM {{ ref('stg_customers') }}
    ) dates

),

calendar AS (

    SELECT generate_series(
        min_date,
        max_date,
        INTERVAL '1 day'
    )::DATE AS full_date
    FROM date_bounds

)

SELECT
    TO_CHAR(full_date, 'YYYYMMDD')::INTEGER AS date_key,
    full_date,
    EXTRACT(DAY FROM full_date)::INTEGER AS day,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    TO_CHAR(full_date, 'FMMonth') AS month_name,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week
FROM calendar
