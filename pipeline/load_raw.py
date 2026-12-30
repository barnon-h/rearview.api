"""Load data/carvana.csv into raw.carvana_listings, exactly as it is in the file.

Every column is stored as text. Cleaning happens later in dbt, so the original
values are always there to check against.

Running this twice gives the same result as running it once: the table is
emptied and refilled in one transaction, so a failed load leaves the old data.
"""
import csv
from pathlib import Path

from warehouse import connect

CSV_PATH = Path( __file__ ).resolve().parent.parent / "data" / "carvana.csv"
EXPECTED_COLUMNS = [ "Name", "Year", "Miles", "Price" ]

CREATE_TABLE = """
    CREATE SCHEMA IF NOT EXISTS raw;
    CREATE TABLE IF NOT EXISTS raw.carvana_listings (
        source_row_number integer PRIMARY KEY,
        name              text NOT NULL,
        year              text NOT NULL,
        miles             text NOT NULL,
        price             text NOT NULL,
        loaded_at         timestamptz NOT NULL DEFAULT now()
    );
"""


def read_rows( path : Path ) -> list[ list[ str ] ]:
    with path.open( newline = "", encoding = "utf-8" ) as f:
        reader = csv.reader( f )
        header = next( reader, None )
        if header != EXPECTED_COLUMNS:
            raise ValueError( f"Expected columns {EXPECTED_COLUMNS}, found {header}" )
        rows = list( reader )

    if not rows:
        raise ValueError( f"{path} has no data rows" )
    return rows


def load( rows : list[ list[ str ] ] ) -> int:
    # The connection block commits at the end, or rolls back on any error
    with connect() as conn, conn.cursor() as cur:
        cur.execute( CREATE_TABLE )
        cur.execute( "TRUNCATE raw.carvana_listings" )
        with cur.copy(
            "COPY raw.carvana_listings ( source_row_number, name, year, miles, price ) FROM STDIN"
        ) as copy:
            for number, row in enumerate( rows, start = 1 ):
                copy.write_row( [ number, *row ] )

        cur.execute( "SELECT count(*) FROM raw.carvana_listings" )
        loaded = cur.fetchone()[ 0 ]
        if loaded != len( rows ):
            raise RuntimeError( f"Read {len( rows )} rows but loaded {loaded}" )
    return loaded


if __name__ == "__main__":
    print( f"Loaded {load( read_rows( CSV_PATH ) )} rows into raw.carvana_listings" )
