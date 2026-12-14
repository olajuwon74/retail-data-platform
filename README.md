# Retail Data Engineering Platform

A retail data engineering project that extracts data from a Supabase PostgreSQL database, loads it into a local PostgreSQL warehouse, transforms it with dbt, and makes it available for analytical queries.

The project demonstrates an end-to-end data engineering workflow, including Python-based ingestion, incremental loading, data quality checks, dimensional modelling, automated testing, and SQL analysis.

## 1. Project Overview

The objective of this project is to build a local retail data warehouse using data from an existing Supabase PostgreSQL database.

The source database contains seven tables under the `shop` schema:

- `categories`
- `customers`
- `addresses`
- `products`
- `orders`
- `order_items`
- `payments`

Rather than querying the source database directly for analytics, the project extracts the data, loads it into a local PostgreSQL staging area, and transforms it into an analytical warehouse using dbt.

The completed pipeline processes 7,565 records across the seven source tables.

## 2. Architecture

The project follows this data flow:

```text
Supabase PostgreSQL
       |
       |  shop schema
       v
Python ETL Pipeline
       |
       |  Extract, validate and load
       v
Local PostgreSQL Warehouse
       |
       |  staging schema
       v
dbt Transformations
       |
       |  Staging models
       |  Dimensions
       |  Fact tables
       v
Analytics Schema
       |
       v
SQL Analysis and Reporting
```
Ingestion approach: This project uses Python for data extraction and loading. I chose this approach to gain practical experience building an ETL pipeline, managing incremental extraction, implementing watermarks, handling database connections, and controlling loading behaviour directly. I have worked with airbyte during the class and also tried out the example we were given as assessment in class and it was much easier, before now i have tried working with python and it was kinda hard so i decided to go thst route again. 
### Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data extraction and ingestion |
| PostgreSQL | Source database and local data warehouse |
| Supabase | Hosted PostgreSQL source |
| SQLAlchemy | Database connection management |
| Psycopg2 | PostgreSQL connectivity |
| Pandas | Handling extracted data |
| dbt Core | Data transformation and testing |
| dbt-postgres | PostgreSQL adapter for dbt |
| DBeaver | Database inspection and SQL validation |
| Git and GitHub | Version control |

## 3. Repository Structure

```text
retail-data-platform/
│
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── extract.py
│   ├── load.py
│   ├── logger.py
│   └── main.py
│
├── dbt/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/
│   │   ├── marts/
│   │   └── sources.yml
│   ├── seeds/
│   │   └── order_status_mapping.csv
│   └── ...
│
├── sql/
│   ├── warehouse_ddl.sql
│   └── analysis_queries.sql
│
├── docs/
│   ├── data_quality.md
│   ├── warehouse_erd.md
│   └── dbt_lineage.png
│
├── tests/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The `logs/` directory is used locally for pipeline logs and is excluded from version control.

## 4. Prerequisites

Before running the project, make sure you have:

- Python 3.12 or later.
- PostgreSQL installed and running locally.
- A Supabase PostgreSQL database with access to the `shop` schema.
- Git installed.
- dbt Core and the PostgreSQL adapter installed through the project's requirements.

DBeaver is recommended for inspecting the database and running SQL queries, but it is not required to execute the pipeline.

## 5. Getting Started

### Step 1: Clone the repository

```bash
git clone https://github.com/olajuwon74/retail-data-platform.git

cd retail-data-platform
```

### Step 2: Create a virtual environment

```bash
python3 -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a local `.env` file using the example:

```bash
cp .env.example .env
```

Open `.env` and provide your own database credentials:

```env
SOURCE_DB_HOST=
SOURCE_DB_PORT=
SOURCE_DB_NAME=
SOURCE_DB_USER=
SOURCE_DB_PASSWORD=

WAREHOUSE_DB_HOST=localhost
WAREHOUSE_DB_PORT=5432
WAREHOUSE_DB_NAME=retail_dw
WAREHOUSE_DB_USER=
WAREHOUSE_DB_PASSWORD=
```

The `SOURCE_DB_` variables are used to connect to the Supabase source database.

The `WAREHOUSE_DB_` variables are used to connect to the local PostgreSQL warehouse.

The source database account should have read-only access to the required `shop` tables.

**Important:** Do not commit your `.env` file or expose database credentials. The `.env.example` file is provided as a template and does not contain actual credentials.

### Step 5: Create the local warehouse database

Connect to your local PostgreSQL server and create the warehouse database:

```sql
CREATE DATABASE retail_dw;
```

The Python pipeline creates the staging schema and its required staging tables when it runs.

### Step 6: Configure dbt

dbt requires a connection profile to connect to the local PostgreSQL warehouse.

Create a `profiles.yml` file in the following directory:

```text
~/.dbt/profiles.yml
```

The profile name must match the `profile` value defined in `dbt/dbt_project.yml`.

Configure the profile with your local PostgreSQL connection details:

- Database: `retail_dw`
- Schema: `analytics`
- Port: `5432`
- Adapter: `postgres`

Use your own PostgreSQL username and password. This file is stored outside the project repository and should never be committed to GitHub.

To verify the connection, run:

```bash
dbt debug --project-dir dbt
```

If the connection is successful, dbt is ready to run.

## 6. Running the Pipeline

### Step 1: Run the Python ETL pipeline

From the project root, with your virtual environment activated:

```bash
python -m src.main
```

The pipeline performs the following operations:

1. Connects to the Supabase source database.
2. Connects to the local PostgreSQL warehouse.
3. Creates the staging schema and required staging tables if they do not exist.
4. Extracts records from the seven source tables.
5. Loads the extracted data into the local staging schema.
6. Uses UPSERT operations to avoid inserting duplicate records during reruns.
7. Maintains extraction watermarks for incremental tables.
8. Writes execution information to the pipeline log.

### Full and Incremental Loading

The pipeline uses different loading strategies depending on the source table.

| Loading strategy | Tables |
|---|---|
| Full load | `categories`, `products` |
| Incremental load | `customers`, `addresses`, `orders`, `order_items`, `payments` |

For incremental tables, the pipeline uses the `updated_at` column to identify records that have changed since the previous successful extraction.

It also uses a shared extraction cutoff, a small overlap when checking the watermark, and UPSERT operations to support safe reruns.

The `order_items` table is extracted and loaded in chunks to avoid processing the entire table in one operation.

Watermarks are only advanced after successful loading.

### Pipeline Logs

Pipeline execution details are written to:

```text
logs/pipeline.log
```

The log captures important execution information, including pipeline startup, extraction activity, loading results, and errors.

## 7. Running dbt Transformations

After the Python pipeline has successfully populated the staging schema, run dbt from the project root.

Run the complete dbt workflow:

```bash
dbt build --project-dir dbt
```

This builds the models and runs the applicable tests and seeds.

### dbt Model Layers

The dbt project is organised into two main transformation layers.

**Staging models**

The staging layer prepares the ingested data for analytical transformations.

It contains:

- `stg_categories`
- `stg_customers`
- `stg_addresses`
- `stg_products`
- `stg_orders`
- `stg_order_items`
- `stg_payments`

**Mart models**

The mart layer contains the dimensional warehouse models.

| Model | Type | Purpose |
|---|---|---|
| `dim_customer` | Dimension | Customer attributes |
| `dim_product` | Dimension | Product and category attributes |
| `dim_date` | Dimension | Calendar attributes |
| `fact_order_items` | Fact | Order-line-level activity |
| `fact_payments` | Fact | Payment-level activity |

The project also includes the `order_status_mapping` seed, which standardises inconsistent order status values.

### Incremental Model

`fact_order_items` is configured as an incremental dbt model.

It uses `order_item_id` as its unique key and tracks source updates so that changed records can be processed without rebuilding the entire fact table on every run.

### Generate dbt Documentation

To generate the dbt documentation:

```bash
dbt docs generate --project-dir dbt
```

To serve the documentation locally:

```bash
dbt docs serve --project-dir dbt
```

The generated documentation includes model information, source definitions, and the lineage graph.

A screenshot of the completed lineage graph is available in:

```text
docs/dbt_lineage.png
```

### Failure and Recovery Demonstration

The pipeline was tested with an intentionally incorrect source database password to simulate a connection failure.

During the failed run:
- The pipeline started and successfully prepared the staging schema and tables.
- The source database rejected the connection because of invalid credentials.
- The pipeline logged the database authentication error and terminated before source extraction began.

To recover, the pipeline was rerun using the valid credentials configured in the local `.env` file. No code changes or warehouse rebuild were required.

The recovery run completed successfully:
- Categories: 8 rows loaded.
- Products: 48 rows loaded.
- Order items: 15 rows extracted and loaded incrementally.
- Customers, addresses, orders and payments: no new records were found.

The pipeline logged `Retail data pipeline completed successfully`, demonstrating that it could recover from a source connection failure and resume normal ingestion.

## 8. Data Warehouse Design

The warehouse follows a star schema, with three dimension tables connected to two fact tables.

### Fact Table Grain

The grain defines what one row in a fact table represents.

| Fact table | Grain |
|---|---|
| `fact_order_items` | One row per order item |
| `fact_payments` | One row per payment |

The dimensions provide descriptive information used to analyse the facts.

### Dimension Tables

- `dim_customer`: Stores customer attributes and a surrogate customer key.
- `dim_product`: Stores product attributes, including category information.
- `dim_date`: Stores calendar attributes for date-based analysis.

Category attributes are included in `dim_product` rather than creating a separate category dimension. This keeps the analytical model simpler and avoids introducing another dimension without a current analytical requirement.

Addresses are retained in staging but are not modelled as a separate dimension because the current analytical questions do not require one.

### Entity Relationship Diagram

The following diagram shows the relationships between the dimensional tables.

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

The full warehouse ERD is also documented in [`docs/warehouse_erd.md`](docs/warehouse_erd.md).

## 9. Data Quality Assessment

A data quality assessment was performed on the seven source tables before loading and transforming the data.

The assessment covered:

- Missing values.
- Duplicate records.
- Invalid numerical values.
- Inconsistent categorical values.
- Date anomalies.
- Referential integrity.
- Financial reconciliation.

### Key Findings

| Data quality check | Finding |
|---|---|
| Missing customer emails | 15 records |
| Missing customer phone numbers | 12 records |
| Missing product cost prices | 5 records |
| Missing payment transaction references | 85 records |
| Missing payment paid dates | 302 records |
| Duplicate normalised customer emails | 10 groups |
| Negative order item quantities | 5 records |
| Negative order total | 1 record |
| Inconsistent order statuses | Multiple representations |

The assessment also identified financial discrepancies between some order totals and their associated successful payments, as well as future-dated records.

These findings were documented rather than silently discarded so that the limitations of the source data remain visible.

The complete assessment is available in [`docs/data_quality.md`](docs/data_quality.md).

## 10. dbt Testing

Data tests were implemented to validate the transformed warehouse models.

The tests cover:

- `not_null` constraints.
- `unique` constraints.
- `relationships` between fact and dimension tables.
- Accepted values for relevant categorical fields.
- Other model-specific data quality expectations.

The completed dbt test run executed **27 tests, all of which passed**.

This provides a validation layer beyond simply checking whether the models build successfully.

## 11. SQL Analysis

Five analytical queries were developed in:

```text
sql/analysis_queries.sql
```

The queries use the dimensional warehouse to answer business questions.

| No. | Business question | SQL techniques |
|---|---|---|
| 1 | What is the monthly revenue, and how does it compare with the previous month? | CTE, `LAG()` |
| 2 | What are the top five products by revenue within each category? | Window functions, `ROW_NUMBER()` |
| 3 | What is each customer's lifetime value, and which value tier do they belong to? | Aggregation, `NTILE()`, `CASE` |
| 4 | What is the payment success rate for each payment method? | Conditional aggregation |
| 5 | How many new and returning customers are there each month? | CTEs, window functions, aggregation |

Each query includes a brief interpretation of its results.

The analysis uses successful payment collections where appropriate. These metrics should be understood as measures of collected payments, rather than a complete accounting measure of net revenue or profit.

## 12. Verifying the Warehouse

The following queries can be used in DBeaver to inspect the transformed warehouse.

### Check dimension row counts

```sql
SELECT COUNT(*) FROM analytics.dim_customer;

SELECT COUNT(*) FROM analytics.dim_product;

SELECT COUNT(*) FROM analytics.dim_date;
```

### Check fact table row counts

```sql
SELECT COUNT(*) FROM analytics.fact_order_items;

SELECT COUNT(*) FROM analytics.fact_payments;
```

### Check staging row counts

```sql
SELECT
    'categories' AS table_name,
    COUNT(*) AS row_count
FROM staging.categories

UNION ALL

SELECT
    'customers',
    COUNT(*)
FROM staging.customers

UNION ALL

SELECT
    'addresses',
    COUNT(*)
FROM staging.addresses

UNION ALL

SELECT
    'products',
    COUNT(*)
FROM staging.products

UNION ALL

SELECT
    'orders',
    COUNT(*)
FROM staging.orders

UNION ALL

SELECT
    'order_items',
    COUNT(*)
FROM staging.order_items

UNION ALL

SELECT
    'payments',
    COUNT(*)
FROM staging.payments;
```

These checks help confirm that the ingestion and transformation steps have populated the expected tables.

## 13. Documentation

Additional project documentation is available in the `docs/` directory.

| File | Description |
|---|---|
| [`data_quality.md`](docs/data_quality.md) | Source data quality assessment and findings |
| [`warehouse_erd.md`](docs/warehouse_erd.md) | Warehouse entity relationship diagram |
| [`dbt_lineage.png`](docs/dbt_lineage.png) | Screenshot of the dbt model lineage |


## 14. Project Outcome

This project demonstrates an end-to-end data engineering workflow, from extracting data from a hosted PostgreSQL source to building and testing a local analytical warehouse.

It brings together Python, PostgreSQL, dbt, and SQL to demonstrate:

- Data extraction and incremental ingestion.
- Idempotent loading and watermark management.
- Staging and dimensional data modelling.
- Transformation and testing with dbt.
- Data quality assessment.
- Analytical SQL development.
- Version control and technical documentation.



## 15. Troubleshooting

The following checks can help resolve common setup and execution issues.

| Issue | What to check |
|---|---|
| Python modules cannot be found | Activate the project virtual environment and run `pip install -r requirements.txt`. |
| Source database connection fails | Check the `SOURCE_DB_` values in your local `.env` file and confirm that the source database is accessible. |
| Local PostgreSQL connection fails | Confirm that PostgreSQL is running, the `retail_dw` database exists, and the `WAREHOUSE_DB_` settings are correct. |
| dbt cannot find the connection profile | Confirm that `~/.dbt/profiles.yml` exists and that its profile name matches the one in `dbt/dbt_project.yml`. |
| dbt models fail to build | Run `dbt debug --project-dir dbt` to check the connection, then inspect the error output from `dbt build --project-dir dbt`. |

**Security note:** Never share or commit `.env` or `profiles.yml` files containing database credentials. Use your own local connection details.

## 15. Project Outcome


**Repository:** [retail-data-platform](https://github.com/olajuwon74/retail-data-platform)