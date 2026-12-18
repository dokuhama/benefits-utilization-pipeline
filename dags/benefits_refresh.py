"""Airflow orchestration for the same locally runnable refresh."""
import os
from pathlib import Path
import shlex

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
import pendulum

ROOT = Path(__file__).resolve().parents[1]
PYTHON = os.environ.get("BENEFITS_PYTHON", str(ROOT / ".venv/bin/python"))

with DAG(
    dag_id="benefits_refresh",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["portfolio", "benefits"],
) as dag:
    tasks = [
        BashOperator(
            task_id=step,
            bash_command=f"exec {shlex.quote(PYTHON)} {shlex.quote(str(ROOT / 'pipeline.py'))} {step}",
            cwd=str(ROOT),
        )
        for step in ("load", "build", "export")
    ]
    tasks[0] >> tasks[1] >> tasks[2]
