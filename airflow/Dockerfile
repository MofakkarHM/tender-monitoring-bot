FROM apache/airflow:3.2.2

USER airflow
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

USER root
RUN PYTHONPATH=/home/airflow/.local/lib/python3.13/site-packages python3 -m playwright install-deps chromium

USER airflow
RUN playwright install chromium