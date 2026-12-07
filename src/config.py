
import os
from dotenv import load_dotenv

# Load environment variables from the project's .env file
load_dotenv()


def get_required_env(variable_name):
    """Return an environment variable or raise an error if missing."""
    value = os.getenv(variable_name)

    if not value:
        raise ValueError(
            f"Required environment variable '{variable_name}' is missing."
        )

    return value


# Supabase source database configuration
SOURCE_DB_CONFIG = {
    "host": get_required_env("SOURCE_DB_HOST"),
    "port": int(get_required_env("SOURCE_DB_PORT")),
    "database": get_required_env("SOURCE_DB_NAME"),
    "user": get_required_env("SOURCE_DB_USER"),
    "password": get_required_env("SOURCE_DB_PASSWORD"),
}

# Local PostgreSQL warehouse configuration
WAREHOUSE_DB_CONFIG = {
    "host": get_required_env("WAREHOUSE_DB_HOST"),
    "port": int(get_required_env("WAREHOUSE_DB_PORT")),
    "database": get_required_env("WAREHOUSE_DB_NAME"),
    "user": get_required_env("WAREHOUSE_DB_USER"),
    "password": get_required_env("WAREHOUSE_DB_PASSWORD"),
}
