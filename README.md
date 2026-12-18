# Benefits Utilization Reporting Pipeline

![Python](https://img.shields.io/badge/Python-3.12-3776AB) ![dbt](https://img.shields.io/badge/dbt-Core-FF694B) ![DuckDB](https://img.shields.io/badge/DuckDB-local-FFF000) ![Airflow](https://img.shields.io/badge/Airflow-orchestration-017CEE)

<p align="center">
  <strong>Auditable Benefits Reporting</strong><br>
  A dbt and Airflow pipeline that links claims to member eligibility, flags exceptions, and reconciles payments before publishing monthly utilization metrics.
</p>

## Table of Contents

- [About](#about)
- [Data Sources](#data-sources)
- [Project Structure](#project-structure)
- [Methodology](#methodology)
- [Key Findings](#key-findings)
- [Runbook](#runbook)
- [Feedback](#feedback)

## About

How many eligible members used their benefit last month, and can Finance tie that count and the payment total back to the source? This project turns a synthetic claims feed into a monthly utilization report for operations and a reconciliation file for audit. The same refresh runs from the command line or as an Airflow DAG.

## Data Sources

All data is generated in [pipeline.py](pipeline.py). It contains no employer, payer, or real member records. The fixture has 100 synthetic members across North and South, 300 eligibility rows from January through March 2026, and 180 raw claim-event rows. These include an exact retransmission, two superseded versions, a denial, a reversal, and a paid claim with no matching eligibility.

## Project Structure

| Path | Purpose |
| --- | --- |
| [pipeline.py](pipeline.py) | Load the fixture, execute dbt, and export checked CSVs |
| [models/](models) | Latest claim state, disposition, utilization, and reconciliation |
| [tests/](tests) | SQL checks for source grain, ambiguous versions, amounts, and reconciliation |
| [check_pipeline.py](check_pipeline.py) | End-to-end assertions, repeatability, and a deliberate failing input |
| [dags/benefits_refresh.py](dags/benefits_refresh.py) | Airflow workflow: load → build and test → export |

## Methodology

1. **Resolve claim versions.** Collapse exact retransmissions and keep the highest version per claim ID. A conflicting event at the same version fails the build instead of relying on an arbitrary tie-breaker.
2. **Match service-month eligibility.** Match on member and service month. Separate reversals, denials, and unmatched paid claims from the headline KPIs, but retain them in reconciliation.
3. **Define utilization before counting.** The numerator is distinct eligible members with at least one included paid claim; the denominator is all eligible members for that region and month, including non-users. Claim counts and paid cents are separate measures. Money stays in integer cents.
4. **Check before exporting.** dbt tests check source grain, statuses, keys, KPI bounds, and whether included claim counts and cents reconcile to the report. Airflow only starts export after the build passes.

## Key Findings

![Monthly utilization by region on synthetic data](examples/utilization.svg)

See the checked [report CSV](examples/monthly_utilization.csv) and [reconciliation CSV](examples/reconciliation.csv).

| Service month | North | South | Overall |
| --- | ---: | ---: | ---: |
| January 2026 | 29/60 (48.33%) | 20/40 (50.00%) | 49/100 (49%) |
| February 2026 | 36/60 (60.00%) | 22/40 (55.00%) | 58/100 (58%) |
| March 2026 | 40/60 (66.67%) | 25/40 (62.50%) | 65/100 (65%) |

- **Claims are not members.** 174 included paid claims came from 172 user-months. Counting claims as people would overstate use.
- **Excluded dollars remain traceable.** Included claims total **$3,444.50**. One paid **$25.00** claim for a member without matching eligibility was excluded, not silently dropped. The other two excluded claims were a reversal and a denial.
- **The controls caught a known error.** Injecting different amounts at the same claim version caused dbt to fail; the previously exported CSVs did not change.

The utilization pattern is built into the synthetic inputs. It demonstrates the calculation, not evidence that a program improved access or that an intervention caused the increase.

## Runbook

From the repository root with Python 3.12 on macOS or Linux:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python pipeline.py
.venv/bin/python -m unittest -v check_pipeline
```

Open `outputs/monthly_utilization.csv` for the six reporting rows and `outputs/reconciliation.csv` for counts and dollars by claim disposition (amounts are in cents). The DuckDB file is `outputs/benefits.duckdb`. A rerun rebuilds the same fixture; it does not append.

### Run the same refresh with Airflow

Use a separate environment for Airflow so its dependency constraints do not affect dbt. The DAG is manually triggered in this demo.

```bash
python3.12 -m venv .venv-airflow
.venv-airflow/bin/python -m pip install "apache-airflow==3.1.8" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.1.8/constraints-3.12.txt"
export AIRFLOW_HOME="$PWD/outputs/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export BENEFITS_PYTHON="$PWD/.venv/bin/python"
mkdir -p "$AIRFLOW_HOME"
.venv-airflow/bin/airflow db migrate
.venv-airflow/bin/airflow dags test benefits_refresh 2026-03-31
```

## Feedback

This is a local portfolio project, not a deployed claims system. It assumes one eligibility row per member-month and uses the latest available claim state, not an as-of finance close. For production, add source freshness and volume thresholds, effective-date eligibility, secure access controls, and versioned snapshots so late reversals can be audited without silently rewriting a closed month. Publish the mart and reconciliation as one versioned release, rather than two individually replaced CSVs.

## Author

Derek Okuhama ·
