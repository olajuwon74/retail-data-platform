import time

import pandas as pd
from sqlalchemy import text

from src.db import get_source_engine
from src.logger import logger


# Only allow extraction from these seven source tables.
SOURCE_TABLES = {
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments",
}


def extract_table(
    table_name,
    watermark=None,
    cutoff=None,
    chunksize=None
):
    """
    Extract records from a source table.

    If a watermark is provided, retrieve records updated
    after that watermark.

    If a cutoff is provided, exclude records updated after
    that cutoff.

    If chunksize is provided, return records in chunks.
    """

    if table_name not in SOURCE_TABLES:
        raise ValueError(f"Unsupported source table: {table_name}")

    query = f"SELECT * FROM shop.{table_name}"
    conditions = []
    parameters = {}

    if watermark is not None:
        conditions.append("updated_at > :watermark")
        parameters["watermark"] = watermark

    if cutoff is not None:
        conditions.append("updated_at <= :cutoff")
        parameters["cutoff"] = cutoff

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY updated_at"

    if table_name == "order_items":
        query += ", order_item_id"
    elif table_name == "categories":
        query += ", category_id"
    elif table_name == "products":
        query += ", product_id"
    elif table_name == "customers":
        query += ", customer_id"
    elif table_name == "addresses":
        query += ", address_id"
    elif table_name == "orders":
        query += ", order_id"
    elif table_name == "payments":
        query += ", payment_id"

    for attempt in range(1, 4):
        engine = None

        try:
            logger.info(
                "Extracting source table: %s (attempt %s)",
                table_name,
                attempt
            )

            engine = get_source_engine()

            with engine.connect() as connection:
                result = pd.read_sql_query(
                    text(query),
                    connection,
                    params=parameters,
                    chunksize=chunksize
                )

                if chunksize is None:
                    logger.info(
                        "Extracted %s rows from %s",
                        len(result),
                        table_name
                    )
                    return result

                return result

        except Exception as error:
            logger.error(
                "Extraction failed for %s on attempt %s: %s",
                table_name,
                attempt,
                error
            )

            if attempt == 3:
                raise

            time.sleep(2)

        finally:
            if engine is not None:
                engine.dispose()



def extract_table_in_chunks(table_name, chunksize=1000):
    """
    Extract a source table in chunks while keeping
    the database connection open until all chunks are read.
    """

    if table_name not in SOURCE_TABLES:
        raise ValueError(f"Unsupported source table: {table_name}")

    if chunksize <= 0:
        raise ValueError("chunksize must be greater than zero.")

    primary_keys = {
        "categories": "category_id",
        "customers": "customer_id",
        "addresses": "address_id",
        "products": "product_id",
        "orders": "order_id",
        "order_items": "order_item_id",
        "payments": "payment_id",
    }

    query = f"""
        SELECT *
        FROM shop.{table_name}
        ORDER BY updated_at, {primary_keys[table_name]}
    """

    for attempt in range(1, 4):
        engine = None

        try:
            logger.info(
                "Extracting %s in chunks of %s (attempt %s)",
                table_name,
                chunksize,
                attempt
            )

            engine = get_source_engine()

            with engine.connect() as connection:
                chunks = pd.read_sql_query(
                    text(query),
                    connection,
                    chunksize=chunksize
                )

                for chunk in chunks:
                    logger.info(
                        "Extracted %s rows from %s",
                        len(chunk),
                        table_name
                    )
                    yield chunk

            return

        except Exception as error:
            logger.error(
                "Chunked extraction failed for %s on attempt %s: %s",
                table_name,
                attempt,
                error
            )

            if attempt == 3:
                raise

            time.sleep(2)

        finally:
            if engine is not None:
                engine.dispose()
