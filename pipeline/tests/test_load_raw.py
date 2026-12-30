import sys
from pathlib import Path

import pytest

sys.path.insert( 0, str( Path( __file__ ).resolve().parent.parent ) )

from load_raw import CSV_PATH, read_rows  # noqa: E402


def write_csv( folder : Path, text : str ) -> Path:
    path = folder / "listings.csv"
    path.write_text( text, encoding = "utf-8" )
    return path

def test_reads_every_row_unchanged( tmp_path ):
    path = write_csv( tmp_path, "Name,Year,Miles,Price\n BMW X,20173,68992,22990\n" )

    assert read_rows( path ) == [ [ " BMW X", "20173", "68992", "22990" ] ]

def test_rejects_unexpected_columns( tmp_path ):
    path = write_csv( tmp_path, "Name,Miles,Year,Price\n BMW X,68992,20173,22990\n" )

    with pytest.raises( ValueError, match = "Expected columns" ):
        read_rows( path )

def test_rejects_file_with_no_rows( tmp_path ):
    with pytest.raises( ValueError, match = "no data rows" ):
        read_rows( write_csv( tmp_path, "Name,Year,Miles,Price\n" ) )

def test_real_file_loads():
    assert len( read_rows( CSV_PATH ) ) == 22000
