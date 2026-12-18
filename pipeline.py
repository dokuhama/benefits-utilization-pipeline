"""Load synthetic data, test the SQL warehouse, then publish audited CSVs."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

import duckdb

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
DB = OUT / "benefits.duckdb"
MARTS = ("monthly_utilization", "reconciliation")


def load_fixture():
    """Replace the two raw inputs transactionally; no real member data is used."""
    OUT.mkdir(exist_ok=True)
    with duckdb.connect(str(DB)) as db:
        db.execute("begin transaction")
        db.execute("""
            create or replace table raw_eligibility as
            select m.y::date as month, i::int as member_id,
                   case when i <= 60 then 'North' else 'South' end as region
            from (values ('2026-01-01'), ('2026-02-01'), ('2026-03-01')) m(y)
            cross join range(1, 101) members(i)
        """)
        db.execute("""
            create or replace table raw_claim_events as
            with redemptions as (
                select row_number() over (order by month, member_id)::int as claim_id,
                       member_id, month + 10 as service_date,
                       (1000 + member_id * 25)::int as amount_cents
                from raw_eligibility
                where member_id <= case month(month) when 1 then 30 when 2 then 36 else 40 end
                   or member_id between 61 and
                      case month(month) when 1 then 80 when 2 then 82 else 85 end
            )
            select claim_id, member_id, service_date, amount_cents,
                   'paid' as status, 1 as version from redemptions
            union all select * from (
                values (1, 1, date '2026-01-11', 1025, 'paid', 1),
                       (1, 1, date '2026-01-11', 0, 'reversed', 2),
                       (1001, 61, date '2026-01-17', 2000, 'paid', 1),
                       (1002, 999, date '2026-02-12', 2500, 'paid', 1),
                       (1003, 5, date '2026-03-12', 0, 'denied', 1),
                       (1004, 6, date '2026-03-13', 500, 'paid', 1),
                       (1004, 6, date '2026-03-13', 1500, 'paid', 2)
            ) extras
        """)
        db.execute("commit")


def build():
    """Run dbt next to the Python interpreter, regardless of the host PATH."""
    command = str(Path(sys.executable).parent / ("dbt.exe" if sys.platform == "win32" else "dbt"))
    subprocess.run([command, "build", "--profiles-dir", str(ROOT)], cwd=ROOT, check=True)


def export():
    """Export only after checks pass; replace each CSV atomically."""
    with duckdb.connect(str(DB), read_only=True) as db:
        for table in MARTS:
            key = "month, region" if table == "monthly_utilization" else "bucket"
            query = db.execute(f"select * from {table} order by {key}")
            handle = NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=OUT, delete=False)
            try:
                with handle:
                    writer = csv.writer(handle)
                    writer.writerow([column[0] for column in query.description])
                    writer.writerows(query.fetchall())
                Path(handle.name).replace(OUT / f"{table}.csv")
            finally:
                Path(handle.name).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", default="run", choices=["run", "load", "build", "export"])
    step = parser.parse_args().step
    if step in ("run", "load"):
        load_fixture()
    if step in ("run", "build"):
        build()
    if step in ("run", "export"):
        export()


if __name__ == "__main__":
    main()
