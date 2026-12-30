"""Connection settings for the Postgres warehouse, read from the environment."""
import os

import psycopg


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host = os.getenv( "WAREHOUSE_HOST", "localhost" ),
        port = os.getenv( "WAREHOUSE_PORT", "5455" ),
        dbname = os.getenv( "WAREHOUSE_DB", "rearview" ),
        user = os.getenv( "WAREHOUSE_USER", "rearview" ),
        password = os.getenv( "WAREHOUSE_PASSWORD", "rearview" ),
    )
