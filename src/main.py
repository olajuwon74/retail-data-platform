
from src.extract import extract_table, extract_table_in_chunks
from src.load import (
    create_staging_schema,
    create_staging_tables,
    load_dataframe
)
from src.logger import logger


def run_pipeline():
    """Run the initial full extraction and staging load."""

    logger.info("Starting retail data pipeline")

    # Prepare the warehouse staging area
    create_staging_schema()
    create_staging_tables()

    # Load tables in foreign-key dependency order
    tables = [
        "categories",
        "customers",
        "addresses",
        "products",
        "orders",
        "payments",
    ]

    for table_name in tables:
        dataframe = extract_table(table_name)
        load_dataframe(table_name, dataframe)

    # Extract and load order_items in chunks
    total_loaded = 0

    for chunk in extract_table_in_chunks(
        "order_items",
        chunksize=1000
    ):
        total_loaded += load_dataframe("order_items", chunk)

    logger.info(
        "Completed order_items load: %s rows",
        total_loaded
    )

    logger.info("Retail data pipeline completed successfully")


if __name__ == "__main__":
    try:
        run_pipeline()
    except Exception:
        logger.exception("Retail data pipeline failed")
        raise
