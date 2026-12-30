"""Measure what the cleaning changed. Prints the numbers quoted in the README.

Run it after the pipeline, since it reads the tables dbt builds. It saves nothing.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import RepeatedKFold, train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor

from warehouse import connect

RAW_ROWS = "SELECT name, year::int, miles::int, price::int FROM raw.carvana_listings ORDER BY source_row_number"

# Each distinct listing, with both its original and its repaired values
BOTH_VERSIONS = """
    SELECT raw.name AS raw_name, raw.year::int AS raw_year, clean.make, clean.model, clean.model_year,
           clean.miles, clean.price_usd, clean.name_repair <> 'none' AS was_repaired
    FROM analytics_intermediate.int_listings_deduplicated AS clean
    JOIN raw.carvana_listings AS raw ON raw.source_row_number = clean.first_source_row
    ORDER BY clean.listing_key
"""


def read( query : str ) -> pd.DataFrame:
    with connect() as conn, conn.cursor() as cur:
        cur.execute( query )
        return pd.DataFrame( cur.fetchall(), columns = [ c.name for c in cur.description ] )


def encode( values : pd.Series ) -> np.ndarray:
    return LabelEncoder().fit_transform( values )


def word( names : pd.Series, position : int ) -> pd.Series:
    """The notebook used word 0 of the name as the make and word 1 as the model."""
    return names.str.split().str[ position ]


def new_model() -> XGBRegressor:
    return XGBRegressor( n_estimators = 100, random_state = 42 )


def score_like_the_notebook( label : str, rows : pd.DataFrame ) -> None:
    x = np.c_[ rows[ "year" ], rows[ "miles" ], encode( word( rows[ "name" ], 0 ) ), encode( word( rows[ "name" ], 1 ) ) ]
    train, test = train_test_split( np.arange( len( rows ) ), test_size = 0.2, random_state = 42 )
    price = rows[ "price" ].to_numpy()
    guess = new_model().fit( x[ train ], price[ train ] ).predict( x[ test ] )

    lines = list( rows.itertuples( index = False, name = None ) )
    in_training = { lines[ i ] for i in train }
    seen = np.mean( [ lines[ i ] in in_training for i in test ] )
    print( f"{label:<24} MAE ${mean_absolute_error( price[ test ], guess ):,.0f}   "
           f"R2 {r2_score( price[ test ], guess ):.2f}   test rows also in training: {seen:.1%}" )


def score_repaired_cars( rows : pd.DataFrame ) -> None:
    price = rows[ "price_usd" ].to_numpy()
    repaired = rows[ "was_repaired" ].to_numpy()
    old_make, old_model = encode( word( rows[ "raw_name" ], 0 ) ), encode( word( rows[ "raw_name" ], 1 ) )

    old_training = np.c_[ rows[ "raw_year" ], rows[ "miles" ], old_make, old_model ]
    # Someone using the API types the real year (2017), never the mangled one (20173)
    old_request = np.c_[ rows[ "model_year" ], rows[ "miles" ], old_make, old_model ]
    clean = np.c_[ rows[ "model_year" ], rows[ "miles" ], encode( rows[ "make" ] ), encode( rows[ "model" ] ) ]

    before, after = [], []
    for train, test in RepeatedKFold( n_splits = 5, n_repeats = 3, random_state = 0 ).split( price ):
        cars = test[ repaired[ test ] ]
        old_guess = new_model().fit( old_training[ train ], price[ train ] ).predict( old_request[ cars ] )
        new_guess = new_model().fit( clean[ train ], price[ train ] ).predict( clean[ cars ] )
        before.append( mean_absolute_error( price[ cars ], old_guess ) )
        after.append( mean_absolute_error( price[ cars ], new_guess ) )

    wins = sum( a < b for a, b in zip( after, before ) )
    print( f"Repaired cars only ({repaired.sum():,} listings): MAE ${np.mean( before ):,.0f} before, "
           f"${np.mean( after ):,.0f} after. Better in {wins} of {len( after )} test folds." )


if __name__ == "__main__":
    raw_rows = read( RAW_ROWS )
    score_like_the_notebook( "Original data", raw_rows )
    score_like_the_notebook( "Repeated rows removed", raw_rows.drop_duplicates() )
    score_repaired_cars( read( BOTH_VERSIONS ) )
