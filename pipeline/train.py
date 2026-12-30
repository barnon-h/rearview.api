"""Train the price model on the cleaned listings and save it for the API.

Compares the same four models as the original notebook, on data with no repeated
rows, so no test row has also been seen in training. The XGBoost model is only
saved if it beats a simple baseline: the median price of that make and model.
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor

from warehouse import connect

MODEL_DIR = Path( __file__ ).resolve().parent.parent / "model"
FEATURES = [ "model_year", "miles", "make_enc", "model_enc" ]
SERVED_MODEL = "xgboost"

QUERY = """
    SELECT model_year, miles, make, model, price_usd
    FROM analytics_marts.ml_training_set
    ORDER BY listing_key  -- fixed order, so the split is the same every run
"""


def read_training_set() -> pd.DataFrame:
    with connect() as conn, conn.cursor() as cur:
        cur.execute( QUERY )
        columns = [ column.name for column in cur.description ]
        return pd.DataFrame( cur.fetchall(), columns = columns )


def score( actual, predicted ) -> dict:
    return {
        "mae": round( float( mean_absolute_error( actual, predicted ) ), 2 ),
        "r2": round( float( r2_score( actual, predicted ) ), 4 ),
    }


def baseline_predictions( train : pd.DataFrame, test : pd.DataFrame ) -> pd.Series:
    medians = train.groupby( [ "make", "model" ] )[ "price_usd" ].median().rename( "guess" )
    guesses = test.join( medians, on = [ "make", "model" ] )[ "guess" ]
    # A car that only appears in the test set gets the overall median
    return guesses.fillna( train[ "price_usd" ].median() )


def main() -> None:
    data = read_training_set()

    make_encoder, model_encoder = LabelEncoder(), LabelEncoder()
    data[ "make_enc" ] = make_encoder.fit_transform( data[ "make" ] )
    data[ "model_enc" ] = model_encoder.fit_transform( data[ "model" ] )

    train, test = train_test_split( data, test_size = 0.2, random_state = 42 )
    # Plain arrays, because the API also predicts from a plain array
    x_train, y_train = train[ FEATURES ].to_numpy(), train[ "price_usd" ]
    x_test, y_test = test[ FEATURES ].to_numpy(), test[ "price_usd" ]

    models = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor( n_estimators = 100, random_state = 42, n_jobs = -1 ),
        "gradient_boosting": GradientBoostingRegressor( n_estimators = 100, random_state = 42 ),
        "xgboost": XGBRegressor( n_estimators = 100, random_state = 42 ),
    }

    scores = { "baseline_median": score( y_test, baseline_predictions( train, test ) ) }
    for name, model in models.items():
        model.fit( x_train, y_train )
        scores[ name ] = score( y_test, model.predict( x_test ) )

    for name, result in scores.items():
        print( f"{name:<18} MAE ${result[ 'mae' ]:>9,.2f}   R2 {result[ 'r2' ]:.4f}" )

    if scores[ SERVED_MODEL ][ "mae" ] >= scores[ "baseline_median" ][ "mae" ]:
        raise SystemExit( f"{SERVED_MODEL} did not beat the baseline, so the saved model was not replaced" )

    joblib.dump( models[ SERVED_MODEL ], MODEL_DIR / "xgboost_model.joblib" )
    joblib.dump( make_encoder, MODEL_DIR / "label_encoder_make.joblib" )
    joblib.dump( model_encoder, MODEL_DIR / "label_encoder_model.joblib" )

    metrics = { "train_rows": len( train ), "test_rows": len( test ), "served_model": SERVED_MODEL, "scores": scores }
    ( MODEL_DIR / "metrics.json" ).write_text( json.dumps( metrics, indent = 2 ) + "\n" )
    print( f"Saved {SERVED_MODEL} to {MODEL_DIR}" )


if __name__ == "__main__":
    main()
