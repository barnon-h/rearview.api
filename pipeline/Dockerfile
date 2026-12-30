FROM apache/airflow:3.4.1-python3.12

# dbt and the ML libraries get their own virtual environments so their
# dependencies can't clash with Airflow's.
COPY requirements.txt requirements-dbt.txt /tmp/

RUN python -m venv /home/airflow/venvs/dbt \
 && /home/airflow/venvs/dbt/bin/pip install --no-cache-dir -r /tmp/requirements-dbt.txt \
 && python -m venv /home/airflow/venvs/ml \
 && /home/airflow/venvs/ml/bin/pip install --no-cache-dir -r /tmp/requirements.txt
