
import pandas as pd

from psycopg2 import sql
from psycopg2.extras import execute_values

from src.db import get_warehouse_connection
from src.logger import logger


# Maps each source table to its primary key.
PRIMARY_KEYS = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}


def create_staging_schema():
    """Create the staging schema if it does not already exist."""

    connection = get_warehouse_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            CREATE SCHEMA IF NOT EXISTS staging;
        """)

        connection.commit()
        logger.info("Staging schema is ready.")

    except Exception:
        connection.rollback()
        logger.exception("Failed to create staging schema.")
        raise

    finally:
        cursor.close()
        connection.close()


def create_staging_tables():
    """Create all staging tables and the ETL watermark table."""

    connection = get_warehouse_connection()
    cursor = connection.cursor()

    try:
        # Categories
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.categories (
                category_id INTEGER PRIMARY KEY,
                category_name TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT categories_category_name_key
                    UNIQUE (category_name)
            );
        """)

        # Customers
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.customers (
                customer_id BIGINT PRIMARY KEY,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                signup_date DATE NOT NULL,
                is_active BOOLEAN NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            );
        """)

        # Addresses
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.addresses (
                address_id BIGINT PRIMARY KEY,
                customer_id BIGINT NOT NULL,
                address_type TEXT NOT NULL,
                address_line TEXT NOT NULL,
                city TEXT NOT NULL,
                state TEXT NOT NULL,
                country TEXT NOT NULL,
                postal_code TEXT,
                is_default BOOLEAN NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT addresses_address_type_check
                    CHECK (address_type IN ('billing', 'shipping')),
                CONSTRAINT addresses_customer_id_fkey
                    FOREIGN KEY (customer_id)
                    REFERENCES staging.customers(customer_id)
            );
        """)

        # Products
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.products (
                product_id BIGINT PRIMARY KEY,
                category_id INTEGER NOT NULL,
                sku TEXT NOT NULL,
                product_name TEXT NOT NULL,
                unit_price NUMERIC(12,2) NOT NULL,
                cost_price NUMERIC(12,2),
                is_active BOOLEAN NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT products_sku_key
                    UNIQUE (sku),
                CONSTRAINT products_category_id_fkey
                    FOREIGN KEY (category_id)
                    REFERENCES staging.categories(category_id)
            );
        """)

        # Orders
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.orders (
                order_id BIGINT PRIMARY KEY,
                customer_id BIGINT NOT NULL,
                shipping_address_id BIGINT,
                order_date TIMESTAMPTZ NOT NULL,
                status TEXT NOT NULL,
                total_amount NUMERIC(12,2) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT orders_customer_id_fkey
                    FOREIGN KEY (customer_id)
                    REFERENCES staging.customers(customer_id),
                CONSTRAINT orders_shipping_address_id_fkey
                    FOREIGN KEY (shipping_address_id)
                    REFERENCES staging.addresses(address_id)
            );
        """)

        # Order items
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.order_items (
                order_item_id BIGINT PRIMARY KEY,
                order_id BIGINT NOT NULL,
                product_id BIGINT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price NUMERIC(12,2) NOT NULL,
                discount_pct NUMERIC(5,2) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT order_items_order_id_fkey
                    FOREIGN KEY (order_id)
                    REFERENCES staging.orders(order_id),
                CONSTRAINT order_items_product_id_fkey
                    FOREIGN KEY (product_id)
                    REFERENCES staging.products(product_id)
            );
        """)

        # Payments
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.payments (
                payment_id BIGINT PRIMARY KEY,
                order_id BIGINT NOT NULL,
                payment_method TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                amount NUMERIC(12,2) NOT NULL,
                transaction_ref TEXT,
                paid_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL,
                CONSTRAINT payments_order_id_fkey
                    FOREIGN KEY (order_id)
                    REFERENCES staging.orders(order_id)
            );
        """)

        # ETL watermarks
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.etl_watermarks (
                table_name TEXT PRIMARY KEY,
                last_successful_watermark TIMESTAMPTZ NOT NULL,
                recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """)

        connection.commit()
        logger.info("All staging tables are ready.")

    except Exception:
        connection.rollback()
        logger.exception("Failed to create staging tables.")
        raise

    finally:
        cursor.close()
        connection.close()


def load_dataframe(table_name, dataframe):
    """
    Insert new records or update existing records
    in the corresponding staging table.
    """

    if table_name not in PRIMARY_KEYS:
        raise ValueError(
            f"Unsupported staging table: {table_name}"
        )

    if dataframe.empty:
        logger.info(
            "No rows to load into staging.%s",
            table_name
        )
        return 0

    columns = list(dataframe.columns)
    primary_key = PRIMARY_KEYS[table_name]

    if primary_key not in columns:
        raise ValueError(
            f"Primary key '{primary_key}' missing from "
            f"{table_name} data."
        )

    update_columns = [
        column for column in columns
        if column != primary_key
    ]

    if not update_columns:
        raise ValueError(
            f"No updateable columns found for {table_name}."
        )

    column_names = sql.SQL(", ").join(
        sql.Identifier(column)
        for column in columns
    )

    update_clause = sql.SQL(", ").join(
        sql.SQL("{} = EXCLUDED.{}").format(
            sql.Identifier(column),
            sql.Identifier(column)
        )
        for column in update_columns
    )

    insert_query = sql.SQL("""
        INSERT INTO staging.{} ({})
        VALUES %s
        ON CONFLICT ({})
        DO UPDATE SET {}
    """).format(
        sql.Identifier(table_name),
        column_names,
        sql.Identifier(primary_key),
        update_clause
    )

    # Convert pandas missing values into Python None
    # so PostgreSQL receives SQL NULL.
    clean_dataframe = (
        dataframe.astype(object)
        .where(pd.notna(dataframe), None)
    )

    records = list(
        clean_dataframe.itertuples(
            index=False,
            name=None
        )
    )

    connection = get_warehouse_connection()
    cursor = connection.cursor()

    try:
        execute_values(
            cursor,
            insert_query.as_string(connection),
            records,
            page_size=1000
        )

        connection.commit()

        logger.info(
            "Loaded %s rows into staging.%s",
            len(records),
            table_name
        )

        return len(records)

    except Exception:
        connection.rollback()

        logger.exception(
            "Failed to load data into staging.%s",
            table_name
        )

        raise

    finally:
        cursor.close()
        connection.close()



def get_watermark(table_name):
    """Retrieve the last successful watermark for a table."""

    if table_name not in PRIMARY_KEYS:
        raise ValueError(f"Unsupported table: {table_name}")

    connection = get_warehouse_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT last_successful_watermark
            FROM staging.etl_watermarks
            WHERE table_name = %s;
        """, (table_name,))

        result = cursor.fetchone()

        if result is None:
            return None

        return result[0]

    finally:
        cursor.close()
        connection.close()


def save_watermark(table_name, watermark):
    """Save or update a table's successful extraction watermark."""

    if table_name not in PRIMARY_KEYS:
        raise ValueError(f"Unsupported table: {table_name}")

    connection = get_warehouse_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO staging.etl_watermarks (
                table_name,
                last_successful_watermark
            )
            VALUES (%s, %s)
            ON CONFLICT (table_name)
            DO UPDATE SET
                last_successful_watermark = EXCLUDED.last_successful_watermark,
                recorded_at = NOW();
        """, (table_name, watermark))

        connection.commit()

        logger.info(
            "Saved watermark for %s: %s",
            table_name,
            watermark
        )

    except Exception:
        connection.rollback()
        logger.exception(
            "Failed to save watermark for %s",
            table_name
        )
        raise

    finally:
        cursor.close()
        connection.close()
