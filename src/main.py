
from datetime import timedelta

from src.extract import (
    extract_table,
    extract_table_in_chunks,
    get_source_cutoff
)

from src.load import (
    create_staging_schema,
    create_staging_tables,
    load_dataframe,
    get_watermark,
    save_watermark
)

from src.logger import logger


# These small reference tables are fully extracted on every run.
FULL_LOAD_TABLES = [
    "categories",
    "products",
]

# These tables use updated_at for incremental extraction.
INCREMENTAL_TABLES = [
    "customers",
    "addresses",
    "orders",
    "order_items",
    "payments",
]

# Preserve foreign-key dependency order.
TABLE_LOAD_ORDER = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments",
]


def run_pipeline():
    """Run the retail data extraction and loading pipeline."""

    logger.info("Starting retail data pipeline")

    # Prepare the warehouse.
    create_staging_schema()
    create_staging_tables()

    # Capture one source timestamp for the entire run.
    run_cutoff = get_source_cutoff()

    for table_name in TABLE_LOAD_ORDER:

        # Small tables are fully extracted on every run.
        if table_name in FULL_LOAD_TABLES:

            logger.info(
                "Running full load for %s",
                table_name
            )

            dataframe = extract_table(table_name)

            load_dataframe(table_name, dataframe)

            continue

        # Retrieve the previous successful watermark.
        watermark = get_watermark(table_name)

        if watermark is None:
            logger.info(
                "No watermark found for %s. "
                "Performing initial full load.",
                table_name
            )

            extraction_watermark = None
            extraction_cutoff = None

        else:
            # Re-read a small overlap to protect against
            # timestamp boundary issues. UPSERT handles replayed rows.
            extraction_watermark = (
                watermark - timedelta(seconds=1)
            )

            extraction_cutoff = run_cutoff

            logger.info(
                "Running incremental load for %s. "
                "Previous watermark: %s",
                table_name,
                watermark
            )

        # order_items is extracted in chunks.
        if table_name == "order_items":

            total_loaded = 0

            for chunk in extract_table_in_chunks(
                table_name,
                chunksize=1000,
                watermark=extraction_watermark,
                cutoff=extraction_cutoff
            ):
                total_loaded += load_dataframe(
                    table_name,
                    chunk
                )

            logger.info(
                "Completed %s load: %s rows",
                table_name,
                total_loaded
            )

        else:
            dataframe = extract_table(
                table_name,
                watermark=extraction_watermark,
                cutoff=extraction_cutoff
            )

            load_dataframe(table_name, dataframe)

        # Advance the watermark only after the complete
        # extraction and loading operation succeeds.
        save_watermark(table_name, run_cutoff)

    logger.info("Retail data pipeline completed successfully")


if __name__ == "__main__":
    try:
        run_pipeline()

    except Exception:
        logger.exception("Retail data pipeline failed")
        raise
