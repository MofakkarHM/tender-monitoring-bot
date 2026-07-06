from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    "owner": "Mofakkar",
    "retries": 1,
}

with DAG(
    dag_id="tender_monitoring_pipeline",
    default_args=default_args,
    description="Scrapes pilot banks, dedupes, and stores tender notices",
    schedule="0 */3 * * *",
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["tender-monitoring"],
) as dag:

    scrape_and_store = BashOperator(
        task_id="scrape_and_store_notices",
        bash_command=(
            "cd /opt/project && "
            "POSTGRES_HOST=tender_bot_postgres "
            "POSTGRES_PORT=5432 "
            "python save_notices.py"
        ),
    )