from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.standard.operators.bash import BashOperator

default_args = {
    "owner": "Mofakkar",
    "retries": 1,
}

with DAG(
    dag_id="tender_monitoring_pipeline",
    default_args=default_args,
    description="Scrapes pilot banks, dedupes, stores, and notifies about new tender notices",
    schedule="0 */3 * * *",
    start_date=datetime(2026, 7, 1),
    catchup=False,
    max_active_runs=1,
    tags=["tender-monitoring"],
) as dag:
    scrape_and_store = BashOperator(
        task_id="scrape_and_store_notices",
        execution_timeout=timedelta(hours=2, minutes=30),
        bash_command=(
            "cd /opt/project && "
            "POSTGRES_HOST=tender_bot_postgres "
            "POSTGRES_PORT=5432 "
            "python save_notices.py"
        ),
    )
    send_notifications = BashOperator(
        task_id="send_notifications",
        execution_timeout=timedelta(minutes=10),
        bash_command=(
            "cd /opt/project && "
            "POSTGRES_HOST=tender_bot_postgres "
            "POSTGRES_PORT=5432 "
            "SMTP_HOST=tender_bot_mailhog "
            "SMTP_PORT=1025 "
            "python send_notifications.py"
        ),
    )
    scrape_and_store >> send_notifications