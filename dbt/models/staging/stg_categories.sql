
SELECT
    category_id,
    TRIM(category_name) AS category_name,
    NULLIF(TRIM(description), '') AS description,
    created_at,
    updated_at
FROM {{ source('retail_dw', 'categories') }}
