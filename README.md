# Rearview.api

Predicts used car prices from year, mileage, make and model. An Airflow pipeline loads 22,000 scraped listings into Postgres, cleans and models them with dbt, and retrains the XGBoost model that a FastAPI service uses.

```mermaid
flowchart LR
    csv[carvana.csv] -->|load_raw| raw[(raw)]
    raw -->|dbt_clean| clean[(staging and<br/>intermediate)]
    clean -->|dbt_marts| marts[(star schema)]
    marts -->|train_model| model[XGBoost model]
    model --> api[FastAPI /predict]
```

Each step runs only if the one before it passed. If a dbt test fails, the model isn't retrained.

## What was wrong with the data

**Model numbers were stuck to the year.** In 2,851 rows (13%), the scraper had taken the digits out of the car's name and put them on the end of the year:

| Name in file | Year in file | Actual car |
| --- | --- | --- |
| `BMW X` | `20173` | 2017 BMW X3 |
| `BMW  Series` | `20153` | 2015 BMW 3 Series |
| `Toyota Runner` | `20194` | 2019 Toyota 4Runner |

All 2,851 rows are repaired, not dropped. Digits go into the double space if there is one, and on the end of the name if not. The 14 names that break both rules are listed in [`vehicle_name_overrides.csv`](pipeline/dbt/seeds/vehicle_name_overrides.csv).

**More than half the rows were repeats.** Of 22,000 rows, 12,683 are exact copies of another row, which leaves 9,317 distinct listings.

## What cleaning changed

| | Average error | R² |
| --- | --- | --- |
| Original data | $1,079 | 0.88 |
| Repeated rows removed | $1,820 | 0.81 |

The original score was too good to be true: 71.7% of the test rows were also in the training data. The lower score is the honest one.

Repairing the names matters most for the cars it affects. For those 1,329 listings, average error falls from $5,405 to $2,683 when the real year is entered. Across all cars it makes little difference to the average error.

The model now in use has an average error of $1,828 and an R² of 0.79 on 1,864 listings it never saw. Guessing the median price for the make and model gives $3,099. All scores are in [`metrics.json`](model/metrics.json).

To reproduce the comparison, run this after the pipeline:

```
docker compose exec airflow /home/airflow/venvs/ml/bin/python /opt/rearview/pipeline/evaluate_cleaning.py
```

## Star schema

`fct_listings` has one row per distinct listing.

| Table | One row per | Main columns |
| --- | --- | --- |
| `fct_listings` | listing | miles, price, times in file, whether the name was repaired |
| `dim_vehicle` | vehicle name | make, model, pickup cab |
| `dim_model_year` | model year | age group |
| `dim_mileage_band` | mileage range | label, minimum, maximum |

Two more tables are built from these: `rpt_price_by_model` for dashboards and `ml_training_set` for training. All of them are in the `analytics_marts` schema.

dbt runs 44 data tests and one unit test. They check, among other things, that every source row is accounted for in the fact table and that every detached digit ends up back in a name.

## Run it

You need Docker.

```
docker compose up --build
```

Open Airflow at http://localhost:8088 and trigger `rearview_pipeline`. Postgres is on `localhost:5455`, with database, user and password all set to `rearview`. The setup is for local use only: Airflow has no login, and both ports accept connections from your own machine only.

To run the API with Python 3.12:

```
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Design choices

- **Raw data is loaded as text and never edited.** All cleaning is in dbt, so any value can be traced back to its line in the file.
- **Loading is safe to repeat.** The table is emptied and refilled in one transaction, so a rerun gives the same result and a failed load keeps the old data.
- **dbt and the ML libraries have their own virtual environments** in the Airflow image, so their dependencies can't conflict with Airflow's.
- **The DAG has no schedule**, because the source is one fixed file. With a live source it would run daily.

## Limits

- The file has no listing ID or VIN. Two rows count as the same listing when name, year, exact mileage and price all match.
- The file has no scrape date, so prices can't be tracked over time.
- `notebooks/car_data.ipynb` is the original exploration and still uses the uncleaned data. The linear regression, random forest and gradient boosting files in `model/` came from it, and the API doesn't use them.
