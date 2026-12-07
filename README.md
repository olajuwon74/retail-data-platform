# retail-data-platform
Data engineering capstone project



## Data Warehouse Architecture

The warehouse uses a star schema consisting of two fact tables and three dimension tables.

### Warehouse ERD

```mermaid
erDiagram
    dim_customer ||--o{ fact_order_items : "customer_key"
    dim_customer ||--o{ fact_payments : "customer_key"
    dim_product ||--o{ fact_order_items : "product_key"
    dim_date ||--o{ fact_order_items : "order_date_key"
    dim_date ||--o{ fact_payments : "payment_created_date_key"
    dim_date ||--o{ fact_payments : "paid_date_key"

    dim_customer {
        bigint customer_key PK
        bigint customer_id
        text first_name
        text last_name
        text email
        text phone
        date signup_date
        boolean is_active
    }

    dim_product {
        bigint product_key PK
        bigint product_id
        text sku
        text product_name
        integer category_id
        text category_name
        numeric unit_price
        numeric cost_price
        boolean is_active
    }

    dim_date {
        integer date_key PK
        date full_date
        integer day
        integer month
        text month_name
        integer quarter
        integer year
        text day_of_week
    }

    fact_order_items {
        bigint order_item_id PK
        bigint order_id
        bigint customer_key FK
        bigint product_key FK
        integer order_date_key FK
        integer quantity
        numeric unit_price
        numeric discount_pct
        numeric line_total
    }

    fact_payments {
        bigint payment_id PK
        bigint order_id
        bigint customer_key FK
        integer payment_created_date_key FK
        integer paid_date_key FK
        text payment_method
        text payment_status
        numeric amount
        text transaction_ref
    }
```

See [warehouse_erd.md](docs/warehouse_erd.md) for the detailed warehouse design.

