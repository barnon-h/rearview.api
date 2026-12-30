"""Rearview pipeline: CSV -> Postgres -> dbt -> retrained price model.

Each step only starts if the one before it succeeded. A failed dbt test
therefore stops bad data from reaching the marts or the model.
"""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PIPELINE = "/opt/rearview/pipeline"
PYTHON = "/home/airflow/venvs/ml/bin/python"
DBT = "/home/airflow/venvs/dbt/bin/dbt"

# The project folder is mounted read-only, so dbt writes its output to /tmp
DBT_ENV = { "DBT_TARGET_PATH": "/tmp/dbt/target", "DBT_LOG_PATH": "/tmp/dbt/logs" }
DBT_DIRS = f"--project-dir {PIPELINE}/dbt --profiles-dir {PIPELINE}/dbt"

with DAG(
    dag_id = "rearview_pipeline",
    description = "Load, clean and model car listings, then retrain the price model",
    # The source is one fixed CSV, so there is nothing new to pick up on a timer.
    # With a live source this would be "@daily".
    schedule = None,
    start_date = datetime( 2026, 1, 1 ),
    catchup = False,
    max_active_runs = 1,
    default_args = { "retries": 2, "retry_delay": timedelta( seconds = 30 ) },
    tags = [ "rearview" ],
    doc_md = __doc__,
):
    load_raw = BashOperator(
        task_id = "load_raw",
        bash_command = f"{PYTHON} {PIPELINE}/load_raw.py",
    )

    # Seeds, staging and intermediate models, plus every test on them
    dbt_clean = BashOperator(
        task_id = "dbt_clean",
        bash_command = f"{DBT} build --select +int_listings_deduplicated --indirect-selection cautious {DBT_DIRS}",
        env = DBT_ENV,
        append_env = True,
        # A failed data test will fail again, so don't waste time retrying
        retries = 0,
    )

    # Star schema and reporting tables, plus every test on them
    dbt_marts = BashOperator(
        task_id = "dbt_marts",
        bash_command = f"{DBT} build --select marts mileage_bands {DBT_DIRS}",
        env = DBT_ENV,
        append_env = True,
        retries = 0,
    )

    train_model = BashOperator(
        task_id = "train_model",
        bash_command = f"{PYTHON} {PIPELINE}/train.py",
        retries = 0,
    )

    load_raw >> dbt_clean >> dbt_marts >> train_model
