
import psycopg2
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import NullPool

from src.config import SOURCE_DB_CONFIG, WAREHOUSE_DB_CONFIG


def get_source_connection():
    """Establish a connection to the read-only Supabase source database."""
    return psycopg2.connect(
        **SOURCE_DB_CONFIG,
        sslmode="require",
        connect_timeout=10
    )


def get_warehouse_connection():
    """Establish a connection to the local PostgreSQL warehouse."""
    return psycopg2.connect(
        **WAREHOUSE_DB_CONFIG,
        connect_timeout=10
    )

def get_source_engine():
    """Create a SQLAlchemy engine for reading the Supabase source."""

    source_url = URL.create(
        drivername="postgresql+psycopg2",
        username=SOURCE_DB_CONFIG["user"],
        password=SOURCE_DB_CONFIG["password"],
        host=SOURCE_DB_CONFIG["host"],
        port=int(SOURCE_DB_CONFIG["port"]),
        database=SOURCE_DB_CONFIG["database"],
    )

    return create_engine(
        source_url,
        connect_args={
            "sslmode": "require",
            "connect_timeout": 10
        },
        poolclass=NullPool,
    )